from fastapi import APIRouter
from sqlalchemy import text
from typing import Optional

from app.database.db import engine
from app.database.historial import guardar_evento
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
    guardar_bd: bool = True,
):
    titulo_low = titulo.lower()
    mensaje_low = mensaje.lower()

    # Solo tratar como teclado interior de casa cuando se indique explícitamente
    # (no basta "casa" suelto porque el acceso principal también incluye "(Casa X)")
    es_casa = (
        (tipo is not None and tipo.strip().lower() == "casa")
        or ("teclado casa" in titulo_low)
        or ("teclado de casa" in mensaje_low)
        or ("por medio de casa" in mensaje_low)
        or ("intento fallido casa" in titulo_low)
    )
    con_camara = not es_casa

    # 1) Guardar en tabla notificaciones evitando duplicados recientes (15 s)
    if guardar_bd:
        mensaje_bd = f"{titulo}: {mensaje}"
        try:
            with engine.connect() as conn:
                ya_existe = conn.execute(
                    text("""
                        SELECT id
                        FROM notificaciones
                        WHERE vivienda_id = :vivienda_id
                        AND (mensaje = :mensaje_solo OR mensaje = :mensaje_completo)
                        AND fecha >= NOW() - INTERVAL '15 seconds'
                        LIMIT 1
                    """),
                    {
                        "vivienda_id": vivienda_id,
                        "mensaje_solo": mensaje,
                        "mensaje_completo": mensaje_bd,
                    }
                ).fetchone()

                if not ya_existe:
                    conn.execute(
                        text("""
                            INSERT INTO notificaciones (mensaje, vivienda_id)
                            VALUES (:mensaje, :vivienda_id)
                        """),
                        {
                            "mensaje": mensaje_bd,
                            "vivienda_id": vivienda_id
                        }
                    )
                    conn.commit()
        except Exception as e:
            print(f"[AVISO] No se pudo guardar en tabla notificaciones: {e}")

    # 2) Guardar bloqueos en historial_accesos (sin duplicar accesos ni fallos de codigos.py)
    es_bloqueo = (
        "bloqueado" in titulo_low
        or "bloqueo" in titulo_low
        or "bloqueado" in mensaje_low
    )
    if es_bloqueo and vivienda_id > 0:
        ubicacion = f"Casa {vivienda_id}" if es_casa else "Ingreso principal"
        try:
            guardar_evento(
                usuario=f"Bloqueo de teclado ({ubicacion})",
                tipo_usuario="Seguridad",
                acceso=False,
                vivienda_id=vivienda_id
            )
        except Exception as e:
            print(f"[AVISO] No se pudo guardar bloqueo en historial_accesos: {e}")

    # 3) Enviar push indicando si lleva acción de cámara o es solo informativa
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