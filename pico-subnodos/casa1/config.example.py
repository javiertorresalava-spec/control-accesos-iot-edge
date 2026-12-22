# =========================================================
# config.example.py — Subnodo Raspberry Pi Pico 2 W (Casa 1)
# Copiar como config.py en la raíz '/' de la Pico 2 W
# y colocar las credenciales reales solo en el dispositivo.
# =========================================================

CASA_ID = 1
NUMERO_CASA = 1

WIFI_SSID = "TU_SSID_24GHZ"
WIFI_PASSWORD = "TU_CLAVE_WIFI_24G"

MQTT_BROKER = "192.168.1.12"
MQTT_PORT = 1883
MQTT_USER = None
MQTT_PASSWORD = None
MQTT_CLIENT_ID = "pico2w_casa1"
MQTT_KEEPALIVE = 60
MQTT_TOPIC_PUERTA = b"casa1/puerta"

API_URL = "http://192.168.1.12:8000"
HTTP_TIMEOUT_SEG = 4

# Pines GPIO validados en la Pico 2 W (Casa 1)
PIN_RELE = 15             # Relé CW-025 (resistencia 1 kΩ en serie)
PIN_LED_VERDE = 16        # LED verde externo (resistencia 220 Ω en serie)
PIN_LED_ROJO = 17         # LED rojo externo (resistencia 220 Ω en serie)

# Lógica eléctrica confirmada (1 = activo en ALTO)
RELE_ACTIVO_EN = 1
LED_VERDE_ACTIVO_EN = 1
LED_ROJO_ACTIVO_EN = 1

# Teclado 4x4 verificado (16/16 teclas OK)
FILAS = [10, 11, 4, 13]
COLUMNAS = [6, 7, 8, 9]

TECLAS = [
    ["1", "2", "3", "A"],
    ["4", "5", "6", "B"],
    ["7", "8", "9", "C"],
    ["*", "0", "#", "D"],
]

TIEMPO_APERTURA_SEG = 3
TIMEOUT_BUFFER_SEG = 15
MAX_INTENTOS = 3
BLOQUEO_SEG = 30
LONGITUD_MAX_PIN = 8
CODIGOS_LOCALES = []
