import requests

URL_AZURE = (
    "https://func-controlaccesosjt2-b5dtgbgthafda4ew.brazilsouth-01.azurewebsites.net/api/GenerarCodigoTemporal"
)


def generar_codigo_azure():

    respuesta = requests.get(
        URL_AZURE,
        timeout=10
    )

    return respuesta.json()
