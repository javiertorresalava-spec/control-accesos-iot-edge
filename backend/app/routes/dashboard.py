from fastapi import APIRouter
from sqlalchemy import text

from app.database.db import engine

router = APIRouter()


@router.get("/dashboard")
def dashboard():

    with engine.connect() as conn:

        viviendas = conn.execute(
            text("SELECT COUNT(*) FROM viviendas")
        ).scalar()

        usuarios = conn.execute(
            text("SELECT COUNT(*) FROM usuarios")
        ).scalar()

        visitantes = conn.execute(
            text("SELECT COUNT(*) FROM visitantes")
        ).scalar()

        codigos = conn.execute(
            text("SELECT COUNT(*) FROM codigos_temporales")
        ).scalar()

        accesos = conn.execute(
            text("SELECT COUNT(*) FROM historial_accesos")
        ).scalar()

    return {
        "resumen": {
            "viviendas": viviendas,
            "usuarios": usuarios,
            "visitantes": visitantes,
            "codigos_temporales": codigos,
            "accesos_registrados": accesos
        },
        "estado_sistema": "Operativo"
    }