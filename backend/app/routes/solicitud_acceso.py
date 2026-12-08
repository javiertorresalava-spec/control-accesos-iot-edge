from fastapi import APIRouter

from app.firebase.notificaciones import enviar_solicitud_acceso

router = APIRouter()


@router.post("/acceso/solicitar")
def solicitar_acceso(vivienda_id: int):

    enviado = enviar_solicitud_acceso(vivienda_id)

    return {
        "ok": enviado
    }