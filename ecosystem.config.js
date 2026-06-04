module.exports = {
  apps: [
    {
      name: "petra-facedetection",
      script: "main.py",
      interpreter: "python",
      cwd: __dirname,
      restart_delay: 5000,
      max_restarts: 10,
      autorestart: true,
      watch: false,
      log_date_format: "YYYY-MM-DD HH:mm:ss",
    },
  ],
};
