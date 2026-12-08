from fastapi import APIRouter
from sqlalchemy import text
from app.database.db import engine
from app.database.historial import guardar_evento

import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.database.evidencias import guardar_evidencia_azure
from app.database.azure_functions import generar_codigo_azure
from app.database.iot_hub import enviar_evento

router = APIRouter()


def _convertir_utc_a_ecuador(fecha_str: str) -> str:
    limpia = str(fecha_str).strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(limpia)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo("UTC"))
    dt_ecuador = dt.astimezone(ZoneInfo("America/Guayaquil")).replace(tzinfo=None)
    return dt_ecuador.isoformat(sep=" ", timespec="microseconds")


@router.post("/codigo/generar")
def generar_codigo(vivienda_id: int):

    respuesta = generar_codigo_azure()
    codigo = respuesta["codigo"]
    expiracion = _convertir_utc_a_ecuador(respuesta["expira"])

    with engine.connect() as conn:

        conn.execute(
            text("""
                INSERT INTO codigos_temporales
                (
                    codigo,
                    vivienda_id,
                    fecha_expiracion
                )
                VALUES
                (
                    :codigo,
                    :vivienda_id,
                    :fecha_expiracion
                )
            """),
            {
                "codigo": codigo,
                "vivienda_id": vivienda_id,
                "fecha_expiracion": expiracion
            }
        )

        conn.commit()

        enviar_evento(
            {
                "evento": "codigo_generado",
                "codigo": codigo,
                "vivienda_id": vivienda_id,
                "fecha_expiracion": expiracion
            }
        )

    return {
        "codigo": codigo,
        "expira": expiracion
    }


@router.post("/codigo/validar")
def validar_codigo(codigo: str):

    with engine.connect() as conn:

        resultado = conn.execute(
            text("""
                SELECT *
                FROM codigos_temporales
                WHERE codigo = :codigo
                AND utilizado = false
                AND fecha_expiracion > NOW()
            """),
            {
                "codigo": codigo
            }
        )

        registro = resultado.fetchone()

        if not registro:

            enviar_evento(
                {
                    "evento": "acceso_fallido",
                    "codigo": codigo
                }
            )

            return {
                "valido": False,
                "mensaje": "Código inválido o expirado"
            }

        conn.execute(
            text("""
                UPDATE codigos_temporales
                SET utilizado = true
                WHERE id = :id
            """),
            {
                "id": registro.id
            }
        )

        conn.commit()

        enviar_evento(
            {
                "evento": "acceso_exitoso",
                "codigo": codigo,
                "vivienda_id": registro.vivienda_id
            }
        )

        guardar_evento(
            usuario=f"Codigo temporal {codigo}",
            tipo_usuario="Visitante",
            acceso=True
        )

        guardar_evidencia_azure(
            usuario=f"Codigo temporal {codigo}",
            tipo_usuario="Visitante",
            ruta_local="/fotos/visitante1.jpg",
            nombre_blob=f"{codigo}.jpg",
            vivienda_id=registro.vivienda_id
        )

        return {
            "valido": True,
            "mensaje": "Acceso permitido"
        }