import os as _os
from pathlib import Path as _Path

def _get_env(key: str) -> str:
    val = _os.getenv(key)
    if val:
        return val
    for parent in _Path(__file__).resolve().parents:
        env_file = parent / ".env"
        if env_file.is_file():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    if k.strip() == key:
                        return v.strip().strip('"').strip("'")
    raise RuntimeError(f"Variable no encontrada en .env: {key}")

import json

from azure.iot.device import (
    IoTHubDeviceClient,
    Message,
)

CONNECTION_STRING = (
    _get_env("AZURE_IOT_CONNECTION_STRING")
)


def enviar_evento(evento):

    client = (
        IoTHubDeviceClient
        .create_from_connection_string(
            CONNECTION_STRING
        )
    )

    mensaje = Message(
        json.dumps(evento)
    )

    print("================================")
    print("ENVIANDO A IOT HUB")
    print(evento)
    print("================================")

    client.send_message(
        mensaje
    )

    client.disconnect()

    print(
        "Evento enviado a Azure IoT Hub"
    )