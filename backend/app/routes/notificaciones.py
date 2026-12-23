from fastapi import APIRouter
from sqlalchemy import text
from typing import Optional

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
    vivienda_id: int = 0,
    tipo: Optional[str] = None,
):
    # Detectar si la alerta viene del teclado interior de una casa (sin cámara)
    es_casa = (
        (tipo and tipo.lower() == "casa")
        or ("casa" in titulo.lower())
        or ("casa" in mensaje.lower())
    )
    con_camara = not es_casa

    # 1) Guardar en la tabla notificaciones para que aparezca en el historial de la app
    try:
        with engine.connect() as conn:
            conn.execute(
                text("""
                    INSERT INTO notificaciones (mensaje, vivienda_id)
                    VALUES (:mensaje, :vivienda_id)
                """),
                {
                    "mensaje": f"{titulo}: {mensaje}",
                    "vivienda_id": vivienda_id
                }
            )
            conn.commit()
    except Exception as e:
        print(f"[AVISO] No se pudo guardar en tabla notificaciones: {e}")

    # 2) Enviar push indicando si lleva acción de cámara o es solo informativa
    enviados = enviar_alerta_seguridad(
        titulo=titulo,
        cuerpo=mensaje,
        vivienda_id=vivienda_id,
        con_camara=con_camara
    )

    return {
        "mensaje": "Alerta procesada",
        "con_camara": con_camara,
        "push_enviados": enviados
    }