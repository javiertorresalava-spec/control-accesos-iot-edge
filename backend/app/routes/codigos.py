from fastapi import APIRouter
from sqlalchemy import text
from typing import Optional
from app.database.db import engine
from app.database.historial import guardar_evento

from datetime import datetime
from zoneinfo import ZoneInfo

from app.database.evidencias import guardar_evidencia_azure
from app.database.azure_functions import generar_codigo_azure
from app.database.iot_hub import enviar_evento

router = APIRouter()

def _convertir_utc_a_ecuador(fecha_str: str) -> str:
    limpia = str(fecha_str).strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(limpia)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo("UTC"))
    dt_ecuador = dt.astimezone(ZoneInfo("America/Guayaquil")).replace(tzinfo=None)
    return dt_ecuador.isoformat(sep=" ", timespec="microseconds")

@router.post("/codigo/generar")
def generar_codigo(vivienda_id: int):
    respuesta = generar_codigo_azure()
    codigo = respuesta["codigo"]
    expiracion = _convertir_utc_a_ecuador(respuesta["expira"])
    with engine.connect() as conn:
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
        enviar_evento(
            {
                "evento": "codigo_generado",
                "codigo": codigo,
                "vivienda_id": vivienda_id,
                "fecha_expiracion": expiracion
            }
        )
    return {
        "codigo": codigo,
        "expira": expiracion
    }

@router.post("/codigo/validar")
def validar_codigo(
    codigo: str,
    vivienda_id: Optional[int] = None,
    punto: str = "principal"
):
    punto_norm = punto.strip().lower()
    if punto_norm not in ("principal", "casa"):
        punto_norm = "principal"

    with engine.connect() as conn:

        # 1) Código permanente de residente (nunca se marca como utilizado)
        if vivienda_id is not None:
            res_usuario = conn.execute(
                text("""
                    SELECT id, nombre, vivienda_id
                    FROM usuarios
                    WHERE codigo_permanente = :codigo
                    AND vivienda_id = :vivienda_id
                """),
                {"codigo": codigo, "vivienda_id": vivienda_id}
            )
        else:
            res_usuario = conn.execute(
                text("""
                    SELECT id, nombre, vivienda_id
                    FROM usuarios
                    WHERE codigo_permanente = :codigo
                """),
                {"codigo": codigo}
            )

        usuario = res_usuario.fetchone()
        if usuario:
            enviar_evento(
                {
                    "evento": "acceso_exitoso",
                    "tipo": "residente",
                    "vivienda_id": usuario.vivienda_id,
                    "punto": punto_norm
                }
            )
            guardar_evento(
                usuario=usuario.nombre,
                tipo_usuario="Residente",
                acceso=True
            )
            return {
                "valido": True,
                "tipo": "residente",
                "nombre": usuario.nombre,
                "vivienda_id": usuario.vivienda_id,
                "mensaje": "Acceso permitido"
            }

        # 2) Código temporal de visitante (ventana de 10 min)
        campo_usado = "utilizado_casa" if punto_norm == "casa" else "utilizado"
        filtro_vivienda = "AND vivienda_id = :vivienda_id" if vivienda_id is not None else ""
        params = {"codigo": codigo}
        if vivienda_id is not None:
            params["vivienda_id"] = vivienda_id

        resultado = conn.execute(
            text(f"""
                SELECT id, vivienda_id
                FROM codigos_temporales
                WHERE codigo = :codigo
                AND {campo_usado} = false
                AND fecha_expiracion > NOW()
                {filtro_vivienda}
            """),
            params
        )

        registro = resultado.fetchone()

        if not registro:
            # Diagnosticar el motivo exacto del rechazo
            check = conn.execute(
                text("""
                    SELECT vivienda_id, fecha_expiracion, utilizado, utilizado_casa
                    FROM codigos_temporales
                    WHERE codigo = :codigo
                    ORDER BY id DESC
                    LIMIT 1
                """),
                {"codigo": codigo}
            ).fetchone()

            if check:
                ahora_ec = datetime.now(ZoneInfo("America/Guayaquil")).replace(tzinfo=None)
                if vivienda_id is not None and check.vivienda_id != vivienda_id:
                    mensaje_error = "Código no pertenece a esta vivienda"
                elif punto_norm == "casa" and check.utilizado_casa:
                    mensaje_error = f"Código ya utilizado en Casa {check.vivienda_id}"
                elif punto_norm == "principal" and check.utilizado:
                    mensaje_error = "Código ya utilizado en entrada principal"
                elif check.fecha_expiracion <= ahora_ec:
                    mensaje_error = "Código expirado"
                else:
                    mensaje_error = "Código inválido o expirado"
            else:
                mensaje_error = "Código inválido"

            enviar_evento(
                {
                    "evento": "acceso_fallido",
                    "codigo": codigo,
                    "vivienda_id": vivienda_id,
                    "punto": punto_norm,
                    "motivo": mensaje_error
                }
            )
            return {
                "valido": False,
                "mensaje": mensaje_error
            }

        conn.execute(
            text(f"""
                UPDATE codigos_temporales
                SET {campo_usado} = true
                WHERE id = :id
            """),
            {"id": registro.id}
        )

        conn.commit()
        enviar_evento(
            {
                "evento": "acceso_exitoso",
                "codigo": codigo,
                "vivienda_id": registro.vivienda_id,
                "punto": punto_norm
            }
        )

        etiqueta_usuario = (
            f"Codigo temporal {codigo}"
            if punto_norm == "principal"
            else f"Codigo temporal {codigo} (Casa {registro.vivienda_id})"
        )
        guardar_evento(
            usuario=etiqueta_usuario,
            tipo_usuario="Visitante",
            acceso=True
        )

        if punto_norm == "principal":
            try:
                guardar_evidencia_azure(
                    usuario=f"Codigo temporal {codigo}",
                    tipo_usuario="Visitante",
                    ruta_local="/fotos/visitante1.jpg",
                    nombre_blob=f"{codigo}.jpg",
                    vivienda_id=registro.vivienda_id
                )
            except Exception as e:
                print(f"[AVISO] No se pudo subir evidencia Azure: {e}")

        return {
            "valido": True,
            "tipo": "visitante",
            "vivienda_id": registro.vivienda_id,
            "mensaje": "Acceso permitido"
        }