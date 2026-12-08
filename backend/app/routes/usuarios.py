from fastapi import APIRouter
from sqlalchemy import text

from app.database.db import engine

router = APIRouter()

@router.get("/usuarios")
def obtener_usuarios():

    with engine.connect() as conn:

        resultado = conn.execute(
            text("""
                SELECT *
                FROM usuarios
                ORDER BY id
            """)
        )

        usuarios = []

        for fila in resultado:

            usuarios.append({
                "id": fila.id,
                "nombre": fila.nombre,
                "codigo_permanente": fila.codigo_permanente,
                "vivienda_id": fila.vivienda_id,
                "rol": fila.rol
            })

        return usuarios

@router.post("/usuario/cambiar-codigo")
def cambiar_codigo(
    vivienda_id: int,
    nuevo_codigo: str
):

    with engine.connect() as conn:

        conn.execute(
            text("""
                UPDATE usuarios
                SET codigo_permanente = :nuevo_codigo
                WHERE vivienda_id = :vivienda_id
            """),
            {
                "nuevo_codigo": nuevo_codigo,
                "vivienda_id": vivienda_id
            }
        )

        conn.commit()

    return {
        "mensaje": "Código actualizado correctamente"
    }
