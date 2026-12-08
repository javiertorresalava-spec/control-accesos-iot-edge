from sqlalchemy import text
from app.database.db import engine
from app.database.iot_hub import enviar_evento


def guardar_evento(usuario, tipo_usuario, acceso, evidencia_foto=None):

    with engine.connect() as conn:

        conn.execute(
            text("""
                INSERT INTO historial_accesos
                (usuario, tipo_usuario, acceso)
                VALUES
                (:usuario, :tipo_usuario, :acceso)
            """),
            {
                "usuario": usuario,
                "tipo_usuario": tipo_usuario,
                "acceso": acceso,
                "evidencia_foto": evidencia_foto
            }
        )

        conn.commit()
        enviar_evento(
            {
                "evento": "acceso_registrado",
                "usuario": usuario,
                "tipo_usuario": tipo_usuario,
                "acceso": acceso
            }
        )
        print("✅ Evento guardado en PostgreSQL")
