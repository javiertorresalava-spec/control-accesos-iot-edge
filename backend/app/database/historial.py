from sqlalchemy import text
from app.database.db import engine
from app.database.iot_hub import enviar_evento

def guardar_evento(usuario, tipo_usuario, acceso, evidencia_foto=None, vivienda_id=None):
    usuario_limpio = str(usuario)[:120]
    tipo_limpio = str(tipo_usuario)[:50]

    with engine.connect() as conn:
        conn.execute(
            text("""
                INSERT INTO historial_accesos
                (usuario, tipo_usuario, acceso, evidencia_foto, vivienda_id)
                VALUES
                (:usuario, :tipo_usuario, :acceso, :evidencia_foto, :vivienda_id)
            """),
            {
                "usuario": usuario_limpio,
                "tipo_usuario": tipo_limpio,
                "acceso": acceso,
                "evidencia_foto": evidencia_foto,
                "vivienda_id": vivienda_id
            }
        )
        conn.commit()

    enviar_evento(
        {
            "evento": "acceso_registrado",
            "usuario": usuario_limpio,
            "tipo_usuario": tipo_limpio,
            "acceso": acceso,
            "vivienda_id": vivienda_id
        }
    )
    print(f"✅ Evento guardado en PostgreSQL (vivienda_id={vivienda_id})")