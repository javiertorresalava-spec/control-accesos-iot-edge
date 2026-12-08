from fastapi import APIRouter
from fastapi import Request

from fastapi.templating import Jinja2Templates

from sqlalchemy import text

from app.database.db import engine

from datetime import datetime

router = APIRouter()

templates = Jinja2Templates(
    directory="app/templates"
)


@router.get("/panel")
def panel(
    request: Request
):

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

        resultado_historial = conn.execute(
            text("""
                SELECT usuario,
                       tipo_usuario
                FROM historial_accesos
                ORDER BY id DESC
                LIMIT 5
            """)
        )

        historial = resultado_historial.fetchall()

        resultado_evidencias = conn.execute(
            text("""
                SELECT evidencia_foto
                FROM historial_accesos
                WHERE evidencia_foto IS NOT NULL
                ORDER BY id DESC
                LIMIT 5
            """)
        )

        evidencias = []

        for fila in resultado_evidencias:

            evidencias.append({
                "foto": fila.evidencia_foto
            })

        residentes = conn.execute(
            text("""
                SELECT COUNT(*)
                FROM historial_accesos
                WHERE tipo_usuario='Residente'
            """)
        ).scalar() or 0

        visitantes_chart = conn.execute(
            text("""
                SELECT COUNT(*)
                FROM historial_accesos
                WHERE tipo_usuario='Visitante'
            """)
        ).scalar() or 0
    
    return templates.TemplateResponse(
        request=request,
        name="panel.html",
        context={
            "fecha": datetime.now(),
            "dashboard": {
                "viviendas": viviendas,
                "usuarios": usuarios,
                "visitantes": visitantes,
                "codigos_temporales": codigos,
                "accesos_registrados": accesos
            },
            
            "historial": historial,
            "evidencias": evidencias,

            "graficos": {
                 "residentes": residentes,
                "visitantes": visitantes_chart
            },
            
            "sistema": {
                "api": "Activa",
                "base_datos": "Conectada",
                "mqtt": "Conectado"
            }
        }
    )

    