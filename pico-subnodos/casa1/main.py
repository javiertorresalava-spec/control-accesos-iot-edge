# =========================================================
# main.py — Control de acceso Casa 1 (Pico 2 W / RP2350)
# MicroPython v1.29.0 + umqtt.simple
# Solo validación de PIN (permanente o temporal <= 10 min)
# con punto=casa y apertura remota MQTT. Sin timbre.
# =========================================================

import gc
import network
import time
from machine import Pin
from umqtt.simple import MQTTClient
import config

# MicroPython v1.29.0 incluye 'requests'; respaldo para 'urequests'
try:
    import requests
except ImportError:
    try:
        import urequests as requests
    except ImportError:
        requests = None

# =========================================================
# 1. VERIFICACIÓN DE PINES E INICIALIZACIÓN SEGURA
# =========================================================
PROHIBIDOS_WIFI = {23, 24, 25, 29}

def validar_config_pines():
    usados = [config.PIN_RELE, config.PIN_LED_VERDE, config.PIN_LED_ROJO]
    usados += config.FILAS + config.COLUMNAS
    conflictos = [p for p in usados if p in PROHIBIDOS_WIFI]
    if conflictos:
        raise ValueError("Pines reservados para Wi-Fi detectados: {}".format(conflictos))
    if len(usados) != len(set(usados)):
        raise ValueError("Hay pines GPIO repetidos en config.py: {}".format(usados))

validar_config_pines()

RELE_ON = 1 if config.RELE_ACTIVO_EN else 0
RELE_OFF = 1 - RELE_ON

LED_V_ON = 1 if config.LED_VERDE_ACTIVO_EN else 0
LED_V_OFF = 1 - LED_V_ON

LED_R_ON = 1 if config.LED_ROJO_ACTIVO_EN else 0
LED_R_OFF = 1 - LED_R_ON

# Estado seguro desde el arranque: relé cerrado y LEDs apagados
rele = Pin(config.PIN_RELE, Pin.OUT, value=RELE_OFF)
led_v = Pin(config.PIN_LED_VERDE, Pin.OUT, value=LED_V_OFF)
led_r = Pin(config.PIN_LED_ROJO, Pin.OUT, value=LED_R_OFF)
led_placa = Pin("LED", Pin.OUT)
led_placa.off()

# Teclado matricial 4x4 (16/16 teclas verificadas)
filas_pins = [Pin(r, Pin.IN) for r in config.FILAS]
cols_pins = [Pin(c, Pin.IN, Pin.PULL_UP) for c in config.COLUMNAS]

estado = {
    "puerta_hasta": None,
    "bloqueado_hasta": None,
    "proximo_parpadeo_bloqueo": 0,
    "led_r_bloqueo_on": False,
    "intentos_fallidos": 0,
    "codigo": "",
    "ultimo_digito_ms": 0,
    "ultima_tecla": None,
}

# =========================================================
# 2. UTILIDADES HTTP, VALIDACIÓN Y ALERTAS
# =========================================================
def url_encode(texto):
    seguros = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.~"
    salida = []
    for b in str(texto).encode("utf-8"):
        if b in seguros:
            salida.append(chr(b))
        elif b == 32:
            salida.append("+")
        else:
            salida.append("%{:02X}".format(b))
    return "".join(salida)

def pulso_led(pin_led, nivel_on, nivel_off, veces=1, ms=120):
    for i in range(veces):
        pin_led.value(nivel_on)
        time.sleep_ms(ms)
        pin_led.value(nivel_off)
        if i < veces - 1:
            time.sleep_ms(ms)

def http_post(url):
    if requests is None:
        print("[HTTP] Librería requests/urequests no disponible.")
        return None, None
    resp = None
    try:
        try:
            resp = requests.post(url, timeout=config.HTTP_TIMEOUT_SEG)
        except TypeError:
            resp = requests.post(url)
        status = resp.status_code
        try:
            data = resp.json()
        except Exception:
            data = resp.text
        return status, data
    except Exception as e:
        print("[HTTP] Error:", e)
        return None, None
    finally:
        if resp is not None:
            try:
                resp.close()
            except Exception:
                pass
        gc.collect()

def enviar_alerta(titulo, mensaje):
    url = (
        "{}/notificaciones/alerta?titulo={}&mensaje={}&vivienda_id={}"
        .format(
            config.API_URL,
            url_encode(titulo),
            url_encode(mensaje),
            config.CASA_ID,
        )
    )
    status, _ = http_post(url)
    print("[ALERTA] HTTP {} -> {}".format(status, titulo))

def validar_codigo_acceso(pin_ingresado):
    if pin_ingresado in config.CODIGOS_LOCALES:
        print("[PIN] Validado localmente.")
        return True, "LOCAL"

    url = (
        "{}/codigo/validar?codigo={}&vivienda_id={}&punto=casa"
        .format(config.API_URL, url_encode(pin_ingresado), config.CASA_ID)
    )
    status, data = http_post(url)
    print("[PIN] HTTP {} | respuesta: {}".format(status, data))

    if status != 200 or not isinstance(data, dict):
        return False, None

    if not bool(data.get("valido", False)):
        return False, None

    # Doble verificación: asegurar que el código pertenezca a esta vivienda
    vid = data.get("vivienda_id")
    if vid is not None and int(vid) != config.CASA_ID:
        print("[PIN] Código válido, pero pertenece a otra vivienda:", vid)
        return False, None

    return True, data.get("tipo", "BACKEND")

# =========================================================
# 3. CONTROL DE PUERTA Y TEMPORIZADORES (NO BLOQUEANTE)
# =========================================================
def abrir_puerta(origen="MQTT"):
    ahora = time.ticks_ms()
    estado["puerta_hasta"] = time.ticks_add(ahora, int(config.TIEMPO_APERTURA_SEG * 1000))
    estado["intentos_fallidos"] = 0
    estado["bloqueado_hasta"] = None
    estado["led_r_bloqueo_on"] = False
    estado["codigo"] = ""

    led_r.value(LED_R_OFF)
    led_v.value(LED_V_ON)
    rele.value(RELE_ON)
    print("[PUERTA] ABIERTA por {} ({} s)".format(origen, config.TIEMPO_APERTURA_SEG))

def cerrar_puerta():
    estado["puerta_hasta"] = None
    rele.value(RELE_OFF)
    led_v.value(LED_V_OFF)
    print("[PUERTA] CERRADA (reposo)")

def actualizar_temporizadores(ahora):
    # Cierre automático de la cerradura
    if estado["puerta_hasta"] is not None:
        if time.ticks_diff(ahora, estado["puerta_hasta"]) >= 0:
            cerrar_puerta()

    # Limpieza del búfer si quedó un código a medio escribir
    if estado["codigo"]:
        if time.ticks_diff(ahora, estado["ultimo_digito_ms"]) >= int(config.TIMEOUT_BUFFER_SEG * 1000):
            estado["codigo"] = ""
            print("[PIN] Tiempo agotado. Búfer limpiado.")

    # Bloqueo temporal tras intentos fallidos
    if estado["bloqueado_hasta"] is not None:
        if time.ticks_diff(ahora, estado["bloqueado_hasta"]) >= 0:
            estado["bloqueado_hasta"] = None
            estado["intentos_fallidos"] = 0
            estado["led_r_bloqueo_on"] = False
            led_r.value(LED_R_OFF)
            print("[SEGURIDAD] Bloqueo finalizado. Teclado operativo.")
        elif time.ticks_diff(ahora, estado["proximo_parpadeo_bloqueo"]) >= 0:
            estado["led_r_bloqueo_on"] = not estado["led_r_bloqueo_on"]
            led_r.value(LED_R_ON if estado["led_r_bloqueo_on"] else LED_R_OFF)
            estado["proximo_parpadeo_bloqueo"] = time.ticks_add(ahora, 400)

# =========================================================
# 4. WI-FI 2,4 GHz Y MQTT
# =========================================================
def iniciar_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    try:
        wlan.config(pm=0xa11140)  # desactiva ahorro de energía
    except Exception:
        pass
    return wlan

def conectar_wifi(wlan, max_espera_s=15):
    if wlan.isconnected():
        return True
    print("[WI-FI] Conectando a '{}'...".format(config.WIFI_SSID))
    try:
        wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
    except Exception as e:
        print("[WI-FI] Error al iniciar conexión:", e)
        return False

    limite = time.ticks_add(time.ticks_ms(), max_espera_s * 1000)
    while not wlan.isconnected() and time.ticks_diff(time.ticks_ms(), limite) < 0:
        actualizar_temporizadores(time.ticks_ms())
        led_placa.toggle()
        time.sleep_ms(250)

    if wlan.isconnected():
        print("[WI-FI] Conectado:", wlan.ifconfig())
        return True

    print("[WI-FI] Sin conexión (status={}).".format(wlan.status()))
    return False

def al_recibir_mqtt(topic, msg):
    cmd = msg.decode("utf-8", "ignore").strip().lower()
    print("[MQTT] {} -> {}".format(topic.decode("utf-8", "ignore"), cmd))

    if cmd == "abrir":
        abrir_puerta(origen="MQTT")
    elif cmd == "cerrar":
        cerrar_puerta()
    else:
        print("[MQTT] Comando no reconocido:", cmd)
        if estado["puerta_hasta"] is None:
            pulso_led(led_r, LED_R_ON, LED_R_OFF, veces=2, ms=120)

def conectar_mqtt():
    try:
        kwargs = {
            "port": config.MQTT_PORT,
            "keepalive": config.MQTT_KEEPALIVE,
        }
        if config.MQTT_USER:
            kwargs["user"] = config.MQTT_USER
            kwargs["password"] = config.MQTT_PASSWORD or ""

        cli = MQTTClient(config.MQTT_CLIENT_ID, config.MQTT_BROKER, **kwargs)
        cli.set_callback(al_recibir_mqtt)
        cli.connect()
        cli.subscribe(config.MQTT_TOPIC_PUERTA)
        led_placa.on()
        print("[MQTT] Conectado a {}:{} | suscrito a {}".format(
            config.MQTT_BROKER,
            config.MQTT_PORT,
            config.MQTT_TOPIC_PUERTA.decode(),
        ))
        return cli
    except Exception as e:
        led_placa.off()
        print("[MQTT] Error al conectar:", e)
        return None

# =========================================================
# 5. LECTURA Y LÓGICA DEL TECLADO 4x4 (SIN TIMBRE)
# =========================================================
def leer_tecla_raw():
    for i, r in enumerate(filas_pins):
        r.init(Pin.OUT, value=0)
        time.sleep_us(150)
        for j, c in enumerate(cols_pins):
            if c.value() == 0:
                r.init(Pin.IN)
                return config.TECLAS[i][j], i, j
        r.init(Pin.IN)
    return None, -1, -1

def procesar_tecla(tecla):
    ahora = time.ticks_ms()

    # Durante bloqueo por intentos fallidos, solo abre por MQTT
    if estado["bloqueado_hasta"] is not None:
        print("[SEGURIDAD] Teclado bloqueado.")
        return

    print("[TECLA] '{}'".format(tecla))

    if tecla in "0123456789":
        if len(estado["codigo"]) < config.LONGITUD_MAX_PIN:
            estado["codigo"] += tecla
            estado["ultimo_digito_ms"] = ahora
            if estado["puerta_hasta"] is None:
                pulso_led(led_v, LED_V_ON, LED_V_OFF, veces=1, ms=80)
        else:
            pulso_led(led_r, LED_R_ON, LED_R_OFF, veces=1, ms=120)
        print("[PIN] Ingresado:", "*" * len(estado["codigo"]))

    elif tecla == "#":
        # Enter: validar código permanente o temporal en backend (punto=casa)
        pin_actual = estado["codigo"]
        estado["codigo"] = ""
        if not pin_actual:
            pulso_led(led_r, LED_R_ON, LED_R_OFF, veces=1, ms=120)
            return

        valido, tipo = validar_codigo_acceso(pin_actual)
        if valido:
            abrir_puerta(origen="TECLADO ({})".format(tipo))
            enviar_alerta(
                "Acceso Casa {}".format(config.NUMERO_CASA),
                "Acceso autorizado por teclado en Casa {}".format(config.NUMERO_CASA),
            )
        else:
            estado["intentos_fallidos"] += 1
            print("[PIN] Inválido ({}/{})".format(
                estado["intentos_fallidos"], config.MAX_INTENTOS
            ))
            pulso_led(led_r, LED_R_ON, LED_R_OFF, veces=2, ms=140)

            if estado["intentos_fallidos"] >= config.MAX_INTENTOS:
                estado["bloqueado_hasta"] = time.ticks_add(
                    ahora, int(config.BLOQUEO_SEG * 1000)
                )
                estado["proximo_parpadeo_bloqueo"] = ahora
                print("[SEGURIDAD] {} intentos fallidos. Bloqueo de {} s.".format(
                    config.MAX_INTENTOS, config.BLOQUEO_SEG
                ))
                enviar_alerta(
                    "Alerta de Seguridad",
                    "Teclado bloqueado {} s por {} intentos fallidos en Casa {}".format(
                        config.BLOQUEO_SEG, config.MAX_INTENTOS, config.NUMERO_CASA
                    ),
                )

    elif tecla == "C":
        # Retroceso: borra el último dígito
        estado["codigo"] = estado["codigo"][:-1]
        estado["ultimo_digito_ms"] = ahora
        pulso_led(led_r, LED_R_ON, LED_R_OFF, veces=1, ms=60)
        print("[PIN] Retroceso:", "*" * len(estado["codigo"]))

    elif tecla == "*":
        # Solo borra el ingreso actual (no llama al timbre)
        estado["codigo"] = ""
        pulso_led(led_r, LED_R_ON, LED_R_OFF, veces=1, ms=140)
        print("[PIN] Borrado.")

    else:
        # Teclas A, B y D sin función en puerta de casa
        if estado["puerta_hasta"] is None:
            pulso_led(led_r, LED_R_ON, LED_R_OFF, veces=1, ms=70)

# =========================================================
# 6. BUCLE PRINCIPAL
# =========================================================
def main():
    print("=== SUBNODO CASA {} INICIANDO ===".format(config.NUMERO_CASA))
    wlan = iniciar_wifi()
    conectar_wifi(wlan, max_espera_s=15)

    cli = conectar_mqtt() if wlan.isconnected() else None
    ultimo_check_wifi = time.ticks_ms()
    ultimo_reintento_mqtt = time.ticks_ms()
    ultimo_ping_mqtt = time.ticks_ms()

    try:
        while True:
            ahora = time.ticks_ms()
            actualizar_temporizadores(ahora)

            # 1) Mantener conexión Wi-Fi
            if not wlan.isconnected():
                led_placa.off()
                cli = None
                if time.ticks_diff(ahora, ultimo_check_wifi) >= 5000:
                    ultimo_check_wifi = ahora
                    conectar_wifi(wlan, max_espera_s=8)

            # 2) Mantener conexión MQTT y escuchar apertura remota
            elif cli is None:
                if time.ticks_diff(ahora, ultimo_reintento_mqtt) >= 5000:
                    ultimo_reintento_mqtt = ahora
                    cli = conectar_mqtt()
                    ultimo_ping_mqtt = time.ticks_ms()
            else:
                try:
                    cli.check_msg()
                    if time.ticks_diff(ahora, ultimo_ping_mqtt) >= 30000:
                        cli.ping()
                        ultimo_ping_mqtt = ahora
                except Exception as e:
                    print("[MQTT] Conexión perdida:", e)
                    try:
                        cli.disconnect()
                    except Exception:
                        pass
                    cli = None
                    led_placa.off()
                    ultimo_reintento_mqtt = ahora

            # 3) Escanear teclado 4x4 con anti-rebote
            tecla, i, j = leer_tecla_raw()
            if tecla is not None and (i, j) != estado["ultima_tecla"]:
                time.sleep_ms(25)
                tecla2, i2, j2 = leer_tecla_raw()
                if (i2, j2) == (i, j):
                    procesar_tecla(tecla)
                    estado["ultima_tecla"] = (i, j)
            elif tecla is None:
                estado["ultima_tecla"] = None

            time.sleep_ms(20)

    finally:
        cerrar_puerta()
        led_r.value(LED_R_OFF)
        led_placa.off()
        if cli is not None:
            try:
                cli.disconnect()
            except Exception:
                pass
main()
