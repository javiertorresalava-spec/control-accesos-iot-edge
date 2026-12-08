import random

from datetime import datetime, timedelta
from fastapi import APIRouter
from sqlalchemy import text

from app.database.db import engine

router = APIRouter()

@router.post("/visitante/registrar")
def registrar_visitante(
    nombre: str,
    vivienda_id: int,
    autorizado_por: str
):

    codigo = str(random.randint(100000, 999999))

    expiracion = datetime.now() + timedelta(minutes=10)

    with engine.connect() as conn:

        conn.execute(
            text("""
                INSERT INTO visitantes
                (
                    nombre,
                    vivienda_id,
                    autorizado_por
                )
                VALUES
                (
                    :nombre,
                    :vivienda_id,
                    :autorizado_por
                )
            """),
            {
                "nombre": nombre,
                "vivienda_id": vivienda_id,
                "autorizado_por": autorizado_por
            }
        )

        conn.execute(
            text("""
                INSERT INTO codigos_temporales
                (
                    codigo,
                    vivienda_id,
                    fecha_expiracion
                )
                VALUES
                (
                    :codigo,
                    :vivienda_id,
                    :fecha_expiracion
                )
            """),
            {
                "codigo": codigo,
                "vivienda_id": vivienda_id,
                "fecha_expiracion": expiracion
            }
        )

        conn.commit()

    return {
        "mensaje": "Visitante registrado correctamente",
        "visitante": nombre,
        "autorizado_por": autorizado_por,
        "codigo_temporal": codigo,
        "expira": expiracion
    }

@router.get("/visitantes")
def obtener_visitantes():

    with engine.connect() as conn:

        resultado = conn.execute(
            text("""
                SELECT *
                FROM visitantes
                ORDER BY id DESC
            """)
        )

        visitantes = []

        for fila in resultado:

            visitantes.append({
                "id": fila.id,
                "nombre": fila.nombre,
                "vivienda_id": fila.vivienda_id,
                "autorizado_por": fila.autorizado_por,
                "fecha_registro": str(fila.fecha_registro)
            })

        return visitantes