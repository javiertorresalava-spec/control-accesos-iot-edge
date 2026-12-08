from fastapi import APIRouter
from sqlalchemy import text

from app.database.db import engine

router = APIRouter()


@router.get("/historial")
def obtener_historial(vivienda_id: int):

    with engine.connect() as conn:

        resultado = conn.execute(
            text("""
                SELECT *
                FROM historial_accesos
                WHERE vivienda_id = :vivienda_id
                ORDER BY id DESC
            """),
            {
                "vivienda_id": vivienda_id
            }
        )

        historial = []

        for fila in resultado:

            historial.append({
                "id": fila.id,
                "usuario": fila.usuario,
                "tipo_usuario": fila.tipo_usuario,
                "acceso": fila.acceso,
                "fecha": str(fila.fecha),
                "vivienda_id": fila.vivienda_id
            })

        return historial