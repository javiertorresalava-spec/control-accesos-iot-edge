from sqlalchemy import text
from app.database.db import engine

def guardar_notificacion(mensaje):

    with engine.connect() as conn:

        conn.execute(
            text("""
                INSERT INTO notificaciones
                (
                    mensaje
                )
                VALUES
                (
                    :mensaje
                )
            """),
            {
                "mensaje": mensaje
            }
        )

        conn.commit()