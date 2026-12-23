import re
import paho.mqtt.client as mqtt

from app.database.historial import guardar_evento
from app.database.notificaciones import guardar_notificacion

_PATRON_CASA = re.compile(r"^casa(\d+)(?:/|$)", re.IGNORECASE)

def on_connect(client, userdata, flags, reason_code, properties=None):
    print("✅ Conectado a MQTT")
    client.subscribe("#")
    print("✅ Suscrito a TODOS los tópicos")

def on_message(client, userdata, msg):
    topic = msg.topic
    mensaje = msg.payload.decode("utf-8", errors="ignore").strip()

    print("================================")
    print("TOPICO:", topic)
    print("MENSAJE:", mensaje)
    print("================================")

    vivienda_id = None
    etiqueta_usuario = mensaje

    match_casa = _PATRON_CASA.match(topic)
    if match_casa:
        vivienda_id = int(match_casa.group(1))
        cmd = mensaje.lower()
        if topic.endswith("/puerta") and cmd == "abrir":
            etiqueta_usuario = f"Apertura remota (Casa {vivienda_id})"
        elif topic.endswith("/puerta") and cmd == "cerrar":
            etiqueta_usuario = f"Cierre remoto (Casa {vivienda_id})"
        else:
            etiqueta_usuario = f"{mensaje} (Casa {vivienda_id})"

    guardar_evento(
        usuario=etiqueta_usuario,
        tipo_usuario="MQTT",
        acceso=True,
        vivienda_id=vivienda_id
    )

    if topic == "timbre/pulsado":
        guardar_notificacion(
            "🔔 Visitante llamando a la puerta"
        )
        print("🔔 Timbre activado")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message