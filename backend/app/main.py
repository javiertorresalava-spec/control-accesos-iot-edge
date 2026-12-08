from fastapi import FastAPI
from sqlalchemy import text

from app.database.db import engine

from contextlib import asynccontextmanager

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

from fastapi.responses import StreamingResponse

from fastapi.staticfiles import StaticFiles

from app.routes.stream import router as stream_router

from app.routes.notificaciones import router as notificaciones_router

from fastapi.middleware.cors import CORSMiddleware

import os

from fastapi import Request

from app.routes import fcm

from app.routes import solicitud_acceso

CAMARA_PORT = 5001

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
        "stream_url":
        f"http://{hostname}:5001/video_feed"
    }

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
            "error":
            "usuario no registrado"
        }

    return {

        "correo": correo,

        "vivienda_id": resultado[0]

    }