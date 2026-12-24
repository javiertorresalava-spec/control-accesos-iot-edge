from fastapi import APIRouter
from sqlalchemy import text

from app.database.db import engine

router = APIRouter()


@router.post("/fcm/registrar")
def registrar_token(
    vivienda_id: int,
    token: str
):

    with engine.connect() as conn:

        conn.execute(
            text("""
                DELETE FROM fcm_tokens
                WHERE vivienda_id = :vivienda_id
                OR token = :token
            """),
            {
                "vivienda_id": vivienda_id,
                "token": token
            }
        )

        conn.execute(
            text("""
                INSERT INTO fcm_tokens
                (
                    vivienda_id,
                    token
                )
                VALUES
                (
                    :vivienda_id,
                    :token
                )
            """),
            {
                "vivienda_id": vivienda_id,
                "token": token
            }
        )

        conn.commit()

    return {
        "mensaje": "Token registrado"
    }