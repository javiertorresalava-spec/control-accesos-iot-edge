from picamera2 import Picamera2
from flask import Flask, Response, request, jsonify
from werkzeug.serving import WSGIRequestHandler
import numpy as np
import socket
import cv2
import time
import threading

app = Flask(__name__)

class LowLatencyHandler(WSGIRequestHandler):
    def setup(self):
        super().setup()
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 32768)

tuning = Picamera2.load_tuning_file("ov5647_noir.json")
picam2 = Picamera2(tuning=tuning)

config = picam2.create_preview_configuration(
    main={"size": (640, 480), "format": "RGB888"},
    buffer_count=2
)
picam2.configure(config)
picam2.start()

picam2.set_controls({
    "AeEnable": True,
    "AwbEnable": True
})

condicion_frame = threading.Condition()
ultimo_frame_bgr = None
ultimo_jpeg_stream = None
frame_id = 0
_cache_mascara = {}

def _obtener_mascara_alsc(alto, ancho):
    clave = (alto, ancho)
    if clave not in _cache_mascara:
        y, x = np.ogrid[:alto, :ancho]
        cy, cx = alto / 2.0, ancho / 2.0
        sigma_y, sigma_x = alto * 0.36, ancho * 0.36
        peso = np.exp(
            -(((y - cy) ** 2) / (2.0 * sigma_y ** 2) + ((x - cx) ** 2) / (2.0 * sigma_x ** 2))
        ).astype(np.float32)

        # Compensa el exceso azul-verdoso central del perfil NoIR en cualquier nivel de luz
        gain_b = 1.0 - (0.18 * peso)
        gain_g = 1.0 - (0.08 * peso)
        gain_r = 1.0 + (0.22 * peso)
        _cache_mascara[clave] = (gain_b, gain_g, gain_r)
    return _cache_mascara[clave]

def corregir_color_noir(frame_bgr):
    alto, ancho = frame_bgr.shape[:2]
    gain_b_centro, gain_g_centro, gain_r_centro = _obtener_mascara_alsc(alto, ancho)

    # 1. Aplanar primero el viñeteo cromático central (ALSC)
    corregido = frame_bgr.astype(np.float32)
    corregido[:, :, 0] *= gain_b_centro
    corregido[:, :, 1] *= gain_g_centro
    corregido[:, :, 2] *= gain_r_centro

    # 2. Balance de blancos global sobre la imagen ya uniformada
    muestra = corregido[::4, ::4]
    b_mean, g_mean, r_mean = muestra.mean(axis=(0, 1))

    if b_mean >= 1.0 and g_mean >= 1.0 and r_mean >= 1.0:
        gain_b = float(np.clip(g_mean / b_mean, 0.55, 1.25))
        gain_r = float(np.clip(g_mean / r_mean, 0.45, 1.30))
        corregido[:, :, 0] *= gain_b
        corregido[:, :, 2] *= gain_r

    corregido = np.clip(corregido, 0, 255).astype(np.uint8)

    # 3. Suavizar saturación si entra radiación IR solar directa
    if r_mean > g_mean * 1.15 or b_mean > g_mean * 1.15:
        hsv = cv2.cvtColor(corregido, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] *= 0.70
        hsv[:, :, 1] = np.clip(hsv[:, :, 1], 0, 255)
        corregido = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

    return corregido

def hilo_captura():
    global ultimo_frame_bgr, ultimo_jpeg_stream, frame_id
    while True:
        frame_crudo = picam2.capture_array()
        frame_bgr = corregir_color_noir(frame_crudo)
        ok, buffer = cv2.imencode(
            ".jpg",
            frame_bgr,
            [int(cv2.IMWRITE_JPEG_QUALITY), 60]
        )
        if ok:
            with condicion_frame:
                ultimo_frame_bgr = frame_bgr
                ultimo_jpeg_stream = buffer.tobytes()
                frame_id += 1
                condicion_frame.notify_all()
        time.sleep(0.08)

threading.Thread(target=hilo_captura, daemon=True).start()

def generar_frames():
    ultimo_enviado = -1
    while True:
        with condicion_frame:
            while frame_id == ultimo_enviado:
                condicion_frame.wait(timeout=1.0)
            if ultimo_jpeg_stream is None:
                continue
            frame_bytes = ultimo_jpeg_stream
            ultimo_enviado = frame_id

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )

@app.route("/video_feed")
def video_feed():
    resp = Response(
        generar_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["X-Accel-Buffering"] = "no"
    resp.direct_passthrough = True
    return resp

@app.route("/capturar", methods=["POST", "GET"])
def capturar():
    nombre = request.args.get("nombre", "captura.jpg")
    ruta = f"/home/capstonejt/proyecto-capstone/fotos/{nombre}"
    with condicion_frame:
        frame = None if ultimo_frame_bgr is None else ultimo_frame_bgr.copy()
    if frame is None:
        frame = corregir_color_noir(picam2.capture_array())
    cv2.imwrite(ruta, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    return jsonify({"ok": True, "ruta": ruta})

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5001,
        threaded=True,
        request_handler=LowLatencyHandler
    )