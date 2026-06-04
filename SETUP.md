# Setup — Face Detection con PM2

## Requisitos previos

- [Node.js](https://nodejs.org/)
- [Python 3.x](https://www.python.org/)
- PM2 instalado globalmente:
  ```powershell
  npm install -g pm2
  ```

## Pasos

### 1. Clonar el repositorio

```powershell
git clone <repo-url>
cd sco-facedetection
```

### 2. Instalar dependencias de Python

```powershell
python -m pip install -r requirements.txt
```

### 3. Crear el archivo `.env`

Crear un archivo `.env` en la raíz del proyecto con las siguientes variables:

```env
RTSP_URL=rtsp://<usuario>:<password>@<ip>:554/Streaming/Channels/101
DEVICE_USER=<usuario>
DEVICE_PASSWORD=<password>
DEVICE_IP=<ip-del-dispositivo>
DOOR_URL=https://<ip>/ISAPI/AccessControl/RemoteControl/door/1
```

### 4. Levantar con PM2

```powershell
pm2 start ecosystem.config.js
```

### 5. Configurar arranque automático con Windows

Para que PM2 y el proceso arranquen solos al iniciar el servidor:

```powershell
pm2 save
npm install -g pm2-windows-startup
pm2-windows-startup install
```

Con esto, cada vez que Windows inicie, PM2 levantará automáticamente el proceso.

---

## Comandos útiles de PM2

| Comando | Descripción |
|---|---|
| `pm2 status` | Ver estado del proceso |
| `pm2 logs petra-facedetection` | Ver logs en tiempo real |
| `pm2 restart petra-facedetection` | Reiniciar el proceso |
| `pm2 stop petra-facedetection` | Detener el proceso |
