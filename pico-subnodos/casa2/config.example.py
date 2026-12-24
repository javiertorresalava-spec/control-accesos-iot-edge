# =========================================================
# config.py — Subnodo Raspberry Pi Pico 2 W (Casa 2)
# =========================================================

# Identificación de la vivienda
CASA_ID = 2
NUMERO_CASA = 2

# Wi-Fi 2,4 GHz RED CASA
WIFI_SSID = "CNT_FIBRA_CHONANAS."
WIFI_PASSWORD = "04**7***J**J"

# Wi-Fi 2,4 GHz RED UNIVERSIDAD
#WIFI_SSID = "Campus"
#WIFI_PASSWORD = "Ud1a20263v3$$$"

# Servidor central (Raspberry Pi 5)
# IP de red casa
MQTT_BROKER = "192.168.1.12"
# IP de red universidad
#MQTT_BROKER = "192.168.1.12"
MQTT_PORT = 1883
MQTT_USER = None          # Cambia si Mosquitto usa autenticación
MQTT_PASSWORD = None
MQTT_CLIENT_ID = "pico2w_casa2"
MQTT_KEEPALIVE = 60
MQTT_TOPIC_PUERTA = b"casa2/puerta"

# IP de red casa
API_URL = "http://192.168.1.12:8000"
# IP de red universidad
#API_URL = "http://192.168.1.12:8000"
HTTP_TIMEOUT_SEG = 10

# Pines GPIO en la Pico 2 W (Casa 2)
PIN_RELE = 15             # Relé CW-025 (resistencia 1 kΩ en serie)
PIN_LED_VERDE = 16        # LED verde externo (resistencia 220 Ω en serie)
PIN_LED_ROJO = 17         # LED rojo externo (resistencia 220 Ω en serie)
PIN_BOTON_SALIDA = 14     # Botón de salida (COM -> GND, NO -> GP14)

# Lógica eléctrica confirmada: 1 = activo en ALTO, 0 = activo en BAJO
RELE_ACTIVO_EN = 1
LED_VERDE_ACTIVO_EN = 1
LED_ROJO_ACTIVO_EN = 1

# Matriz de teclado 4x4 (borneras 1..8 de izquierda a derecha, saltando GND en pin 13)
FILAS = [6, 7, 8, 9]          # GP6: 1,2,3,A | GP7: 4,5,6,B | GP8: 7,8,9,C | GP9: *,0,#,D
COLUMNAS = [10, 11, 12, 13]   # GP10: 1,4,7,* | GP11: 2,5,8,0 | GP12: 3,6,9,# | GP13: A,B,C,D

TECLAS = [
    ["1", "2", "3", "A"],
    ["4", "5", "6", "B"],
    ["7", "8", "9", "C"],
    ["*", "0", "#", "D"],
]

# Tiempos y seguridad de acceso local
TIEMPO_APERTURA_SEG = 10
TIEMPO_APERTURA_BOTON_SEG = 5
TIMEOUT_BUFFER_SEG = 15   # Limpia dígitos sin confirmar tras 15 s de inactividad
MAX_INTENTOS = 3
BLOQUEO_SEG = 30
LONGITUD_MAX_PIN = 8

# Opcional solo para pruebas offline (dejar [] en operación normal)
CODIGOS_LOCALES = []