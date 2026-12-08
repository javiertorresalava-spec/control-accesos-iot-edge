import time
from sqlalchemy import text
from app.database.db import engine
from app.firebase.firebase_push import enviar_notificacion

# Registra la última vivienda a la que le tocaron el timbre (válido por 3 minutos)
_ultima_llamada = {
    "vivienda_id": 0,
    "timestamp": 0.0,
}
VENTANA_LLAMADA_SEGUNDOS = 180


def enviar_solicitud_acceso(vivienda_id: int):
    _ultima_llamada["vivienda_id"] = vivienda_id
    _ultima_llamada["timestamp"] = time.time()

    with engine.connect() as conn:
        resultados = conn.execute(
            text("""
                SELECT token
                FROM fcm_tokens
                WHERE vivienda_id = :vivienda_id
            """),
            {"vivienda_id": vivienda_id}
        ).fetchall()

    if not resultados:
        print(f"No existe token para Casa {vivienda_id}")
        return False

    titulo = f"Timbre - Casa {vivienda_id}"
    cuerpo = f"Alguien está llamando a la puerta de Casa {vivienda_id}"

    for fila in resultados:
        try:
            enviar_notificacion(
                fila.token,
                titulo,
                cuerpo,
                data={
                    "tipo": "timbre",
                    "vivienda_id": str(vivienda_id),
                    "titulo": titulo,
                    "cuerpo": cuerpo
                },
                alta_prioridad=True
            )
        except Exception as e:
            print(f"Error enviando timbre push: {e}")

    return True


def enviar_alerta_seguridad(titulo: str, cuerpo: str, vivienda_id: int = 0):
    # Si el evento no trae vivienda_id explícito, asociarlo a la casa que recibió
    # el timbrazo en los últimos 3 minutos
    if vivienda_id == 0:
        tiempo_transcurrido = time.time() - _ultima_llamada["timestamp"]
        if (
            _ultima_llamada["vivienda_id"] > 0
            and tiempo_transcurrido <= VENTANA_LLAMADA_SEGUNDOS
        ):
            vivienda_id = _ultima_llamada["vivienda_id"]

    # Si nadie tocó el timbre previamente (ej. un residente digitando mal su PIN),
    # no enviar alertas push masivas a los teléfonos de los vecinos
    if vivienda_id == 0:
        print("Alerta sin timbrazo previo; se omite envío push a teléfonos.")
        return 0

    with engine.connect() as conn:
        resultados = conn.execute(
            text("""
                SELECT token
                FROM fcm_tokens
                WHERE vivienda_id = :vivienda_id
            """),
            {"vivienda_id": vivienda_id}
        ).fetchall()

    if not resultados:
        print(f"No existen tokens FCM registrados para Casa {vivienda_id}")
        return 0

    es_bloqueo = "bloqueado" in titulo.lower() or "bloqueado" in cuerpo.lower()
    titulo_casa = f"{titulo} (Casa {vivienda_id})"

    enviados = 0
    for fila in resultados:
        try:
            if es_bloqueo:
                enviar_notificacion(
                    fila.token,
                    titulo_casa,
                    cuerpo,
                    data={
                        "tipo": "bloqueo",
                        "vivienda_id": str(vivienda_id),
                        "titulo": titulo_casa,
                        "cuerpo": cuerpo
                    },
                    alta_prioridad=True
                )
            else:
                enviar_notificacion(
                    fila.token,
                    titulo_casa,
                    cuerpo,
                    data={
                        "tipo": "seguridad",
                        "vivienda_id": str(vivienda_id),
                        "titulo": titulo_casa,
                        "cuerpo": cuerpo
                    },
                    alta_prioridad=False
                )
            enviados += 1
        except Exception as e:
            print(f"Error enviando alerta push: {e}")

    return enviados