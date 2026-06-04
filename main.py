import cv2
import os
import time
import urllib.request
from datetime import datetime
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
import requests
from requests.auth import HTTPDigestAuth
from dotenv import load_dotenv

load_dotenv()

RTSP_URL = os.getenv("RTSP_URL")
DEVICE_USER = os.getenv("DEVICE_USER")
DEVICE_PASSWORD = os.getenv("DEVICE_PASSWORD")
DOOR_URL = os.getenv("DOOR_URL")

CAPTURES_DIR = "captures"
DETECTION_DELAY = 2.0   # segundos que el rostro debe estar quieto antes de guardar
MOVEMENT_THRESHOLD = 0.04  # movimiento máximo permitido (relativo al frame)
COOLDOWN = 1.0          # segundos de espera entre capturas
GRACE_PERIOD = 1.5      # segundos tolerados sin rostro antes de reiniciar
MIN_CONFIDENCE = 0.8    # confianza mínima de detección (0-1)
MODEL_PATH = "blaze_face_short_range.tflite"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite"

os.makedirs(CAPTURES_DIR, exist_ok=True)

if not os.path.exists(MODEL_PATH):
    print("[*] Descargando modelo de detección facial...")
    urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    print("[*] Modelo descargado.")

DOOR_BODY = """<RemoteControlDoor xmlns="http://www.isapi.org/ver20/XMLSchema" version="2.0">
    <cmd>open</cmd>
</RemoteControlDoor>"""

def open_door():
    try:
        response = requests.put(
            DOOR_URL,
            data=DOOR_BODY,
            auth=HTTPDigestAuth(DEVICE_USER, DEVICE_PASSWORD),
            headers={"Content-Type": "application/xml"},
            verify=False,
            timeout=5
        )
        print(f"[*] Puerta abierta. Status: {response.status_code}")
    except Exception as e:
        print(f"[!] Error abriendo puerta: {e}")

def capture_face(frame, bbox):
    x, y, w, h = bbox
    margin_x = int(w * 0.5)
    margin_top = int(h * 0.6)
    margin_bottom = int(h * 0.4)
    x1 = max(0, x - margin_x)
    y1 = max(0, y - margin_top)
    x2 = min(frame.shape[1], x + w + margin_x)
    y2 = min(frame.shape[0], y + h + margin_bottom)
    face_crop = frame[y1:y2, x1:x2]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(CAPTURES_DIR, f"face_{timestamp}.jpg")
    cv2.imwrite(filename, face_crop)
    print(f"[+] Rostro guardado: {filename}")
    return filename

def main():
    print(f"[*] Conectando a {RTSP_URL}...")
    cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

    if not cap.isOpened():
        print("[!] No se pudo conectar al stream. Verificar IP/credenciales.")
        return

    w_stream = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h_stream = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps_stream = cap.get(cv2.CAP_PROP_FPS)
    print(f"[*] Stream conectado. Resolución: {w_stream}x{h_stream} @ {fps_stream:.1f}fps. Detectando rostros...")

    face_detected_at = None
    face_lost_at = None
    last_capture_at = 0
    best_frame = None
    best_face = None
    last_face_center = None  # centro del rostro en el frame anterior

    base_options = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.FaceDetectorOptions(
        base_options=base_options,
        min_detection_confidence=MIN_CONFIDENCE
    )

    with vision.FaceDetector.create_from_options(options) as detector:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[!] Error leyendo frame. Reconectando...")
                time.sleep(1)
                cap.release()
                cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
                continue

            frame_h, frame_w = frame.shape[:2]

            # MediaPipe requiere RGB
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            results = detector.detect(mp_image)

            now = time.time()
            in_cooldown = (now - last_capture_at) < COOLDOWN

            detections = results.detections if results.detections else []

            # Filtrar solo rostros de frente usando keypoints
            frontal_detections = []
            for det in detections:
                kp = det.keypoints
                nose = kp[2]
                right_ear = kp[4]
                left_ear = kp[5]
                # Simetría de orejas respecto a la nariz
                dist_right = abs(nose.x - right_ear.x)
                dist_left = abs(nose.x - left_ear.x)
                # ratio cercano a 1 = frente, muy distinto de 1 = perfil
                if dist_right == 0 or dist_left == 0:
                    continue
                ear_ratio = min(dist_right, dist_left) / max(dist_right, dist_left)
                if ear_ratio > 0.55:
                    # Verificar que el rostro esté completamente dentro del frame
                    bb = det.bounding_box
                    margin = 10  # píxeles de margen desde el borde
                    if (bb.origin_x > margin and
                        bb.origin_y > margin and
                        bb.origin_x + bb.width < frame_w - margin and
                        bb.origin_y + bb.height < frame_h - margin):
                        frontal_detections.append(det)

            if len(frontal_detections) > 0 and not in_cooldown:
                # Tomar la detección con mayor confianza
                best_det = max(frontal_detections, key=lambda d: d.categories[0].score)
                bbox = best_det.bounding_box
                x = bbox.origin_x
                y = bbox.origin_y
                w = bbox.width
                h = bbox.height
                face_rect = (x, y, w, h)

                face_lost_at = None

                # Calcular centro del rostro actual
                cx = (x + w / 2) / frame_w
                cy = (y + h / 2) / frame_h
                current_center = (cx, cy)

                # Detectar movimiento respecto al frame anterior
                if last_face_center is not None:
                    movement = ((cx - last_face_center[0]) ** 2 + (cy - last_face_center[1]) ** 2) ** 0.5
                    if movement > MOVEMENT_THRESHOLD:
                        # Rostro se movió, reiniciar temporizador
                        face_detected_at = None
                        best_frame = None
                        best_face = None

                last_face_center = current_center

                if face_detected_at is None:
                    face_detected_at = now
                    print("[*] Rostro quieto detectado, esperando 3 segundos...")

                # Guardar el frame con el rostro más grande
                if best_face is None or (w * h) > (best_face[2] * best_face[3]):
                    best_frame = frame.copy()
                    best_face = face_rect

                # Dibujar rectángulo
                elapsed = now - face_detected_at
                color = (0, 255, 0) if elapsed >= 1.0 else (0, 200, 255)
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                cv2.putText(frame, f"Quieto... {elapsed:.1f}s", (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

                # Guardar después de DETECTION_DELAY segundos quieto
                if elapsed >= DETECTION_DELAY and best_frame is not None:
                    capture_face(best_frame, best_face)
                    open_door()
                    last_capture_at = now
                    face_detected_at = None
                    face_lost_at = None
                    best_frame = None
                    best_face = None

            elif not in_cooldown:
                last_face_center = None
                if face_detected_at is not None:
                    if face_lost_at is None:
                        face_lost_at = now
                    elif (now - face_lost_at) > GRACE_PERIOD:
                        print("[*] Rostro perdido, reiniciando detección.")
                        face_detected_at = None
                        face_lost_at = None
                        best_frame = None
                        best_face = None

            cv2.imshow("Petra - Face Detection", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
