from app.database.historial import guardar_evento

from app.database.notificaciones import guardar_notificacion

import paho.mqtt.client as mqtt

def on_connect(client, userdata, flags, reason_code, properties=None):
    print("✅ Conectado a MQTT")

    client.subscribe("#")

    print("✅ Suscrito a TODOS los tópicos")

def on_message(client, userdata, msg):

    mensaje = msg.payload.decode()

    print("================================")
    print("TOPICO:", msg.topic)
    print("MENSAJE:", mensaje)
    print("================================")

    guardar_evento(
        usuario=mensaje,
        tipo_usuario="MQTT",
        acceso=True
    )

    if msg.topic == "timbre/pulsado":
        guardar_notificacion(
            "🔔 Visitante llamando a la puerta"
        )
        print("🔔 Timbre activado")

client = mqtt.Client()

client.on_connect = on_connect
client.on_message = on_message