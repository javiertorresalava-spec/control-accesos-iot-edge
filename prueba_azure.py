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

from azure.storage.blob import BlobServiceClient

CONNECTION_STRING = _get_env("AZURE_STORAGE_CONNECTION_STRING")

cliente = BlobServiceClient.from_connection_string(
    CONNECTION_STRING
)

print("Conexión correcta")

contenedores = cliente.list_containers()

for c in contenedores:
    print(c["name"])
