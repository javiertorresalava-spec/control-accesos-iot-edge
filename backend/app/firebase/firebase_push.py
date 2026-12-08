import firebase_admin
from firebase_admin import credentials, messaging
from pathlib import Path

firebase_app = None

def inicializar_firebase():
    global firebase_app

    if firebase_app is not None:
        return firebase_app

    ruta_json = Path(__file__).parent / "controlaccesosjt-firebase-adminsdk-fbsvc-374bea2f22.json"
    cred = credentials.Certificate(str(ruta_json))
    firebase_app = firebase_admin.initialize_app(cred)

    return firebase_app

def enviar_notificacion(token, titulo, cuerpo, data=None, alta_prioridad=False):
    inicializar_firebase()

    if alta_prioridad and data is not None:
        # Mensaje solo de datos: evita que Android lo atrape como banner normal
        # y fuerza la ejecución en segundo plano con fullScreenIntent
        mensaje = messaging.Message(
            data=data,
            android=messaging.AndroidConfig(
                priority="high",
            ),
            token=token
        )
    else:
        # Notificación estándar para ingresos normales (residente / visitante)
        mensaje = messaging.Message(
            notification=messaging.Notification(
                title=titulo,
                body=cuerpo
            ),
            data=data or {},
            android=messaging.AndroidConfig(
                priority="high",
                notification=messaging.AndroidNotification(
                    channel_id="accesos_channel",
                    priority="high",
                    visibility="public",
                ),
            ),
            token=token
        )

    return messaging.send(mensaje)