from fastapi import FastAPI, Request, HTTPException
from sqlalchemy import text
from contextlib import asynccontextmanager
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os
import paho.mqtt.publish as mqtt_publish

from app.database.db import engine
from app.mqtt.client import client

from app.routes.viviendas import router as viviendas_router
from app.routes.usuarios import router as usuarios_router
from app.routes.historial import router as historial_router
from app.routes.codigos import router as codigos_router
from app.routes.visitantes import router as visitantes_router
from app.routes.dashboard import router as dashboard_router
from app.routes.camara import router as camara_router
from app.routes.fotos import router as fotos_router
from app.routes.evidencias import router as evidencias_router
from app.routes.panel import router as panel_router
from app.routes.stream import router as stream_router
from app.routes.notificaciones import router as notificaciones_router
from app.routes import fcm
from app.routes import solicitud_acceso

CAMARA_PORT = 5001

AUDIOS_PERMITIDOS = {
    "residente_atendiendo",
    "acomodar_camara",
    "un_momento",
    "no_autorizado",
}

@asynccontextmanager
async def lifespan(app):
    print("Intentando conectar a Mosquitto...")
    try:
        client.connect("mosquitto", 1883, 60)
        print("Conexion realizada")
        client.loop_start()
    except Exception as e:
        print(f"Error MQTT: {e}")

    yield

    client.loop_stop()
    client.disconnect()

app = FastAPI(
    title="Control de Accesos API",
    version="1.0",
    lifespan=lifespan
)

@app.get("/camara")
def obtener_camara(request: Request):
    host = request.headers.get("host")
    hostname = host.split(":")[0]
    return {
        "stream_url": f"http://{hostname}:5001/video_feed"
    }

@app.post("/portero/audio")
def emitir_audio_portero(mensaje: str):
    if mensaje not in AUDIOS_PERMITIDOS:
        raise HTTPException(status_code=400, detail="Mensaje de audio no válido")
    try:
        mqtt_publish.single(
            topic="portero/audio",
            payload=mensaje,
            hostname="mosquitto",
            port=1883,
        )
        return {"status": "ok", "audio_emitido": mensaje}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error publicando audio: {e}")

app.include_router(viviendas_router)
app.include_router(usuarios_router)
app.include_router(historial_router)
app.include_router(codigos_router)
app.include_router(visitantes_router)
app.include_router(dashboard_router)
app.include_router(camara_router)
app.include_router(fotos_router)
app.include_router(evidencias_router)
app.include_router(panel_router)
app.include_router(stream_router)
app.include_router(notificaciones_router)
app.include_router(fcm.router)
app.include_router(solicitud_acceso.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "mensaje": "Backend funcionando correctamente"
    }

@app.get("/status")
def status():
    with engine.connect() as conn:
        resultado = conn.execute(
            text("SELECT COUNT(*) FROM viviendas")
        )
        total = resultado.scalar()

    return {
        "estado": "activo",
        "total_viviendas": total
    }

@app.get("/resumen")
def obtener_resumen(vivienda_id: int):
    with engine.connect() as conn:
        fila_hist = conn.execute(
            text("""
                SELECT
                    COUNT(*) FILTER (
                        WHERE acceso IS TRUE
                          AND LOWER(TRIM(COALESCE(tipo_usuario, ''))) IN ('residente', 'visitante')
                          AND fecha >= date_trunc('day', LOCALTIMESTAMP)
                    ) AS reg_hoy,
                    COUNT(*) FILTER (
                        WHERE acceso IS TRUE
                          AND LOWER(TRIM(COALESCE(tipo_usuario, ''))) IN ('residente', 'visitante')
                          AND fecha >= date_trunc('week', LOCALTIMESTAMP)
                    ) AS reg_semana,
                    COUNT(*) FILTER (
                        WHERE acceso IS TRUE
                          AND LOWER(TRIM(COALESCE(tipo_usuario, ''))) IN ('residente', 'visitante')
                          AND fecha >= date_trunc('month', LOCALTIMESTAMP)
                    ) AS reg_mes,
                    COUNT(*) FILTER (
                        WHERE acceso IS TRUE
                          AND LOWER(TRIM(COALESCE(tipo_usuario, ''))) IN ('residente', 'visitante')
                    ) AS reg_todo,
                    COUNT(*) FILTER (
                        WHERE evidencia_foto IS NOT NULL
                          AND TRIM(evidencia_foto) <> ''
                          AND fecha >= date_trunc('day', LOCALTIMESTAMP)
                    ) AS fotos_hoy,
                    COUNT(*) FILTER (
                        WHERE evidencia_foto IS NOT NULL
                          AND TRIM(evidencia_foto) <> ''
                          AND fecha >= date_trunc('week', LOCALTIMESTAMP)
                    ) AS fotos_semana,
                    COUNT(*) FILTER (
                        WHERE evidencia_foto IS NOT NULL
                          AND TRIM(evidencia_foto) <> ''
                          AND fecha >= date_trunc('month', LOCALTIMESTAMP)
                    ) AS fotos_mes,
                    COUNT(*) FILTER (
                        WHERE evidencia_foto IS NOT NULL
                          AND TRIM(evidencia_foto) <> ''
                    ) AS fotos_todo
                FROM historial_accesos
                WHERE vivienda_id = :vivienda_id
            """),
            {"vivienda_id": vivienda_id},
        ).mappings().one()

        fila_notif = conn.execute(
            text("""
                SELECT
                    COUNT(*) FILTER (
                        WHERE fecha >= date_trunc('day', LOCALTIMESTAMP)
                    ) AS alertas_hoy,
                    COUNT(*) FILTER (
                        WHERE fecha >= date_trunc('week', LOCALTIMESTAMP)
                    ) AS alertas_semana,
                    COUNT(*) FILTER (
                        WHERE fecha >= date_trunc('month', LOCALTIMESTAMP)
                    ) AS alertas_mes,
                    COUNT(*) AS alertas_todo
                FROM notificaciones
                WHERE vivienda_id = :vivienda_id
            """),
            {"vivienda_id": vivienda_id},
        ).mappings().one()

    return {
        "vivienda_id": vivienda_id,
        "hoy": {
            "registros": int(fila_hist["reg_hoy"] or 0),
            "alertas": int(fila_notif["alertas_hoy"] or 0),
            "fotos": int(fila_hist["fotos_hoy"] or 0),
        },
        "semana": {
            "registros": int(fila_hist["reg_semana"] or 0),
            "alertas": int(fila_notif["alertas_semana"] or 0),
            "fotos": int(fila_hist["fotos_semana"] or 0),
        },
        "mes": {
            "registros": int(fila_hist["reg_mes"] or 0),
            "alertas": int(fila_notif["alertas_mes"] or 0),
            "fotos": int(fila_hist["fotos_mes"] or 0),
        },
        "todo": {
            "registros": int(fila_hist["reg_todo"] or 0),
            "alertas": int(fila_notif["alertas_todo"] or 0),
            "fotos": int(fila_hist["fotos_todo"] or 0),
        },
    }

app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)

@app.post("/auth/test")
def auth_test(data: dict):
    return {
        "mensaje": "token recibido",
        "correo": data.get("correo"),
    }

@app.post("/auth/login")
def login(data: dict):
    correo = data["correo"]

    with engine.connect() as conn:
        resultado = conn.execute(
            text("""
                SELECT vivienda_id
                FROM usuarios_vivienda
                WHERE correo = :correo
            """),
            {
                "correo": correo
            }
        ).fetchone()

    if resultado is None:
        return {
            "error": "usuario no registrado"
        }

    return {
        "correo": correo,
        "vivienda_id": resultado[0]
    }