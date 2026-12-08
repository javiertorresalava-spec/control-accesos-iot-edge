from backend.app.database.azure_storage import subir_imagen

def guardar_evidencia_local(
    ruta_local,
    nombre_blob
):

    url = subir_imagen(
        ruta_local,
        nombre_blob
    )

    return url
