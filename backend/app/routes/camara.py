from fastapi import APIRouter
from datetime import datetime
import subprocess

router = APIRouter()


@router.get("/captura")
def capturar_imagen():

    nombre = datetime.now().strftime(
        "%Y%m%d_%H%M%S.jpg"
    )

    ruta = f"/fotos/{nombre}"

    subprocess.run([
        "rpicam-still",
        "-o",
        ruta
    ])

    return {
        "mensaje": "Imagen capturada correctamente",
        "archivo": nombre
    }