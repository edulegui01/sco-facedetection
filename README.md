# Petra Face Detection

Sistema de detección facial que conecta a una cámara IP via RTSP, detecta rostros de frente y abre una puerta automáticamente.

## Requisitos

- Python 3.8+
- Node.js (para PM2)

## Instalación

**1. Instalar dependencias Python:**
```
python -m pip install -r requirement.txt --user
```

**2. Crear el archivo `.env` con las credenciales de la cámara:**
```
RTSP_URL=rtsp://usuario:contraseña@ip:554/Streaming/Channels/101
DEVICE_USER=usuario
DEVICE_PASSWORD=contraseña
DEVICE_IP=ip
DOOR_URL=https://ip/ISAPI/AccessControl/RemoteControl/door/1
```

## Correr manualmente (con ventana visual)

```
python main.py
```

Presionar `q` para salir.

## Correr con PM2 en Windows (sin ventana, rama `headless`)

**1. Instalar PM2:**
```
npm install -g pm2
npm install -g pm2-windows-startup
```

**2. Levantar el proceso:**
```
pm2 start ecosystem.config.js
```

**3. Configurar arranque automático al iniciar Windows:**
```
pm2-windows-startup install
pm2 save
```

## Comandos PM2 útiles

| Comando | Descripción |
|---|---|
| `pm2 status` | Ver estado de los procesos |
| `pm2 logs petra-facedetection` | Ver logs en vivo |
| `pm2 stop petra-facedetection` | Detener el proceso |
| `pm2 restart petra-facedetection` | Reiniciar el proceso |
| `pm2 delete petra-facedetection` | Eliminar el proceso de PM2 |
