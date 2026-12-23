from sqlalchemy import text

from app.database.db import engine
from app.database.azure_storage import subir_imagen

def guardar_evidencia(
    usuario,
    tipo_usuario,
    url_foto,
    vivienda_id
):
    with engine.connect() as conn:
        conn.execute(
            text("""
                INSERT INTO historial_accesos
                (
                    usuario,
                    tipo_usuario,
                    acceso,
                    evidencia_foto,
                    vivienda_id
                )
                VALUES
                (
                    :usuario,
                    :tipo_usuario,
                    true,
                    :evidencia_foto,
                    :vivienda_id
                )
            """),
            {
                "usuario": usuario,
                "tipo_usuario": tipo_usuario,
                "evidencia_foto": url_foto,
                "vivienda_id": vivienda_id
            }
        )
        conn.commit()

def guardar_evidencia_azure(
    usuario,
    tipo_usuario,
    ruta_local,
    nombre_blob,
    vivienda_id,
    registrar_historial=True
):
    url = subir_imagen(
        ruta_local,
        nombre_blob
    )

    if registrar_historial:
        guardar_evidencia(
            usuario,
            tipo_usuario,
            url,
            vivienda_id
        )

    return url