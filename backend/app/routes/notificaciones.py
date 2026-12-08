from fastapi import APIRouter
from sqlalchemy import text

from app.database.db import engine
from app.firebase.notificaciones import enviar_alerta_seguridad

router = APIRouter()

@router.get("/notificaciones")
def obtener_notificaciones(vivienda_id: int = 0):
    with engine.connect() as conn:
        if vivienda_id > 0:
            resultado = conn.execute(
                text("""
                    SELECT *
                    FROM notificaciones
                    WHERE vivienda_id = :vivienda_id
                    ORDER BY id DESC
                    LIMIT 50
                """),
                {"vivienda_id": vivienda_id}
            )
        else:
            resultado = conn.execute(
                text("""
                    SELECT *
                    FROM notificaciones
                    ORDER BY id DESC
                    LIMIT 30
                """)
            )

        notificaciones = []
        for fila in resultado:
            vid = getattr(fila, "vivienda_id", 0) or 0
            notificaciones.append({
                "id": fila.id,
                "mensaje": fila.mensaje,
                "leida": getattr(fila, "leida", False),
                "vivienda_id": vid,
                "fecha": str(fila.fecha)
            })

        return notificaciones


@router.post("/notificaciones/alerta")
def disparar_alerta_push(
    titulo: str,
    mensaje: str,
    vivienda_id: int = 0
):
    enviados = enviar_alerta_seguridad(
        titulo=titulo,
        cuerpo=mensaje,
        vivienda_id=vivienda_id
    )

    return {
        "mensaje": "Alerta procesada",
        "push_enviados": enviados
    }