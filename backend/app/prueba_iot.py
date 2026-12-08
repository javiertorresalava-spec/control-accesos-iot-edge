from database.iot_hub import enviar_evento

evento = {
    "evento": "prueba_capstone",
    "estado": "ok",
    "vivienda_id": 1
}

enviar_evento(evento)

print("Prueba enviada")
