from fastapi import APIRouter
from sqlalchemy import text
from app.database.evidencias import guardar_evidencia
from app.database.db import engine

router = APIRouter()

@router.post("/evidencia/registrar")
def registrar_evidencia(
    usuario: str,
    tipo_usuario: str,
    foto: str,
    vivienda_id: int
):
    guardar_evidencia(
        usuario,
        tipo_usuario,
        foto,
        vivienda_id
    )

    return {
        "mensaje": "Evidencia registrada correctamente"
    }

@router.get("/evidencias")
def obtener_evidencias(vivienda_id: int = 0):
    with engine.connect() as conn:
        if vivienda_id > 0:
            resultado = conn.execute(
                text("""
                    SELECT *
                    FROM historial_accesos
                    WHERE evidencia_foto IS NOT NULL
                    AND vivienda_id = :vivienda_id
                    ORDER BY id DESC
                    LIMIT 30
                """),
                {"vivienda_id": vivienda_id}
            )
        else:
            resultado = conn.execute(
                text("""
                    SELECT *
                    FROM historial_accesos
                    WHERE evidencia_foto IS NOT NULL
                    ORDER BY id DESC
                    LIMIT 20
                """)
            )

        evidencias = []
        for fila in resultado:
            vid = getattr(fila, "vivienda_id", 0) or 0
            tipo = getattr(fila, "tipo_usuario", "") or ""
            evidencias.append({
                "id": fila.id,
                "usuario": fila.usuario,
                "tipo_usuario": tipo,
                "vivienda_id": vid,
                "foto": fila.evidencia_foto,
                "fecha": str(fila.fecha)
            })

        return evidencias