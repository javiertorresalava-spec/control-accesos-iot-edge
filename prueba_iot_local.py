from iot_hub_local import enviar_evento

enviar_evento(
    {
        "evento": "prueba_teclado",
        "estado": "ok"
    }
)
