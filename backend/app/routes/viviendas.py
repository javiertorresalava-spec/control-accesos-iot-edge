from fastapi import APIRouter
from sqlalchemy import text

from app.database.db import engine

router = APIRouter()


@router.get("/viviendas")
def obtener_viviendas():

    with engine.connect() as conn:

        resultado = conn.execute(
            text("""
                SELECT *
                FROM viviendas
                ORDER BY id
            """)
        )

        viviendas = []

        for fila in resultado:

            viviendas.append({
                "id": fila.id,
                "numero_vivienda": fila.numero_vivienda,
                "responsable": fila.responsable,
                "estado": fila.estado
            })

        return viviendas