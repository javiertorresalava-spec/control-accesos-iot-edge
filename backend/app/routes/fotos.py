from fastapi import APIRouter
from fastapi.responses import FileResponse

import os

router = APIRouter()

RUTA_FOTOS = "/fotos"


@router.get("/fotos")
def listar_fotos():

    if not os.path.exists(RUTA_FOTOS):

        return {
            "fotos": []
        }

    archivos = sorted(
        os.listdir(RUTA_FOTOS),
        reverse=True
    )

    return {
        "total": len(archivos),
        "fotos": archivos
    }

@router.get("/ultima-foto")
def ultima_foto():

    archivos = sorted(
        os.listdir(RUTA_FOTOS),
        reverse=True
    )

    if not archivos:

        return {
            "mensaje": "No existen fotografías"
        }

    return {
        "archivo": archivos[0]
    }

@router.get("/foto/{nombre}")
def obtener_foto(nombre: str):

    ruta = f"{RUTA_FOTOS}/{nombre}"

    if not os.path.exists(ruta):

        return {
            "mensaje": "Fotografía no encontrada"
        }

    return FileResponse(ruta)