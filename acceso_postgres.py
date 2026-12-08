import RPi.GPIO as GPIO
import psycopg2
import time
import subprocess
import requests

from gpiozero import OutputDevice, LED
from time import sleep
from datetime import datetime
from iot_hub_local import enviar_evento
from evidencia_local import guardar_evidencia_local
from evidencia_bd_local import guardar_evidencia_bd

# ==========================================
# CONFIGURACIÓN DE HARDWARE (GPIO)
# ==========================================
relay = OutputDevice(17, active_high=True)
led_verde = LED(26)
led_rojo = LED(19)

ROWS = [18, 23, 24, 25]
COLS = [12, 16, 20, 21]

TECLAS = [
    ['1', '2', '3', 'A'],
    ['4', '5', '6', 'B'],
    ['7', '8', '9', 'C'],
    ['*', '0', '#', 'D']
]

GPIO.setmode(GPIO.BCM)

for row in ROWS:
    GPIO.setup(row, GPIO.OUT)
    GPIO.output(row, GPIO.HIGH)

for col in COLS:
    GPIO.setup(col, GPIO.IN, pull_up_down=GPIO.PUD_UP)

# ==========================================
# VARIABLES DE ESTADO
# ==========================================
codigo_ingresado = ""
intentos_fallidos = 0
bloqueado = False
tiempo_bloqueo = 0
ultimo_intento_fallido = 0.0
TIEMPO_REINICIO_INTENTOS = 300  # 5 minutos (300 s) de inactividad para reiniciar fallos

casa_llamada_actual = 0
tiempo_llamada_actual = 0.0
VENTANA_LLAMADA_CASA = 180  # 3 minutos de sesión activa tras tocar timbre


def obtener_casa_en_llamada():
    global casa_llamada_actual, tiempo_llamada_actual
    if casa_llamada_actual > 0 and (time.time() - tiempo_llamada_actual) <= VENTANA_LLAMADA_CASA:
        return casa_llamada_actual
    casa_llamada_actual = 0
    tiempo_llamada_actual = 0.0
    return 0


# ==========================================
# FUNCIONES DE BASE DE DATOS Y NOTIFICACIONES
# ==========================================
def conectar_bd():
    return psycopg2.connect(
        host="localhost",
        database="controlaccesos",
        user="capstone",
        password="capstone123"
    )


def validar_codigo(codigo):
    conexion = conectar_bd()
    cursor = conexion.cursor()

    # 1. Validar código permanente de residente
    cursor.execute("""
        SELECT nombre, vivienda_id
        FROM usuarios
        WHERE codigo_permanente = %s
    """, (codigo,))
    usuario = cursor.fetchone()

    if usuario:
        conexion.close()
        return {
            "valido": True,
            "tipo": "residente",
            "nombre": usuario[0],
            "vivienda_id": usuario[1]
        }

    # 2. Validar código temporal de visitante (verificando uso y expiración)
    cursor.execute("""
        SELECT id, vivienda_id, utilizado, (fecha_expiracion <= NOW()) AS expirado
        FROM codigos_temporales
        WHERE codigo = %s
        ORDER BY id DESC
        LIMIT 1
    """, (codigo,))
    temporal = cursor.fetchone()

    if temporal:
        temp_id, temp_vivienda_id, temp_utilizado, temp_expirado = temporal

        if temp_utilizado:
            conexion.close()
            return {
                "valido": False,
                "motivo": "ya_utilizado",
                "vivienda_id": temp_vivienda_id
            }

        if temp_expirado:
            conexion.close()
            return {
                "valido": False,
                "motivo": "expirado",
                "vivienda_id": temp_vivienda_id
            }

        cursor.execute("""
            UPDATE codigos_temporales
            SET utilizado = true
            WHERE id = %s
        """, (temp_id,))
        conexion.commit()
        conexion.close()

        return {
            "valido": True,
            "tipo": "visitante",
            "vivienda_id": temp_vivienda_id,
            "codigo": codigo
        }

    conexion.close()
    return {"valido": False, "motivo": "invalido"}


def guardar_historial(usuario, tipo_usuario, acceso):
    conexion = conectar_bd()
    cursor = conexion.cursor()

    cursor.execute("""
        INSERT INTO historial_accesos (usuario, tipo_usuario, acceso)
        VALUES (%s, %s, %s)
    """, (usuario, tipo_usuario, acceso))

    conexion.commit()
    conexion.close()
    print("✅ Historial guardado")


def guardar_notificacion(mensaje, vivienda_id):
    conexion = conectar_bd()
    cursor = conexion.cursor()

    if vivienda_id == 0:
        cursor.execute("SELECT id FROM viviendas")
        viviendas = cursor.fetchall()

        if viviendas:
            for v in viviendas:
                cursor.execute("""
                    INSERT INTO notificaciones (mensaje, vivienda_id)
                    VALUES (%s, %s)
                """, (mensaje, v[0]))
        else:
            for vid in (1, 2):
                cursor.execute("""
                    INSERT INTO notificaciones (mensaje, vivienda_id)
                    VALUES (%s, %s)
                """, (mensaje, vid))
    else:
        cursor.execute("""
            INSERT INTO notificaciones (mensaje, vivienda_id)
            VALUES (%s, %s)
        """, (mensaje, vivienda_id))

    conexion.commit()
    conexion.close()
    print("✅ Notificación guardada")


def enviar_push_alerta(titulo, mensaje, vivienda_id=0):
    try:
        requests.post(
            "http://localhost:8000/notificaciones/alerta",
            params={
                "titulo": titulo,
                "mensaje": mensaje,
                "vivienda_id": vivienda_id
            },
            timeout=5
        )
        print("📲 Push de alerta enviada")
    except Exception as e:
        print(f"⚠️ Error enviando push de alerta: {e}")


# ==========================================
# FUNCIONES DE CONTROL FÍSICO
# ==========================================
def abrir_puerta():
    print("✅ ABRIENDO PUERTA")
    relay.on()
    sleep(10)
    relay.off()


def capturar_foto():
    nombre = datetime.now().strftime("%Y%m%d_%H%M%S.jpg")
    ruta = f"/home/capstonejt/proyecto-capstone/fotos/{nombre}"

    try:
        resp = requests.post(
            "http://localhost:5001/capturar",
            params={"nombre": nombre},
            timeout=5
        )
        if resp.status_code == 200:
            return ruta, nombre
    except Exception as e:
        print(f"⚠️ Stream no disponible, usando rpicam-still: {e}")

    subprocess.run([
        "rpicam-still",
        "--tuning-file", "/usr/share/libcamera/ipa/rpi/vc4/ov5647_noir.json",
        "-t", "500",
        "-o", ruta
    ])

    return ruta, nombre


def apagar_leds():
    led_verde.off()
    led_rojo.off()


def acceso_correcto():
    led_rojo.off()
    led_verde.on()


def acceso_incorrecto():
    led_verde.off()
    led_rojo.on()


# ==========================================
# LÓGICA PRINCIPAL DEL TECLADO
# ==========================================
def procesar_tecla(tecla):
    global codigo_ingresado
    global intentos_fallidos
    global bloqueado
    global tiempo_bloqueo
    global ultimo_intento_fallido
    global casa_llamada_actual
    global tiempo_llamada_actual

    ahora = time.time()

    if bloqueado:
        if ahora >= tiempo_bloqueo:
            bloqueado = False
            intentos_fallidos = 0
            ultimo_intento_fallido = 0.0
            print("✅ Sistema desbloqueado")
        else:
            restante = int(tiempo_bloqueo - ahora)
            print(f"🔒 Bloqueado {restante}s")
        return

    # Reiniciar contador si superó el tiempo de inactividad desde el último fallo
    if intentos_fallidos > 0 and ultimo_intento_fallido > 0:
        if (ahora - ultimo_intento_fallido) >= TIEMPO_REINICIO_INTENTOS:
            print(
                f"🔄 Contador de intentos fallidos reiniciado por inactividad "
                f"({TIEMPO_REINICIO_INTENTOS}s)"
            )
            intentos_fallidos = 0
            ultimo_intento_fallido = 0.0

    # Confirmar código ingresado (#)
    if tecla == "#":
        print(f"Código ingresado: {codigo_ingresado}")
        resultado = validar_codigo(codigo_ingresado)

        if resultado["valido"]:
            intentos_fallidos = 0
            ultimo_intento_fallido = 0.0
            casa_llamada_actual = 0
            tiempo_llamada_actual = 0.0
            vivienda_id = resultado["vivienda_id"]

            if resultado["tipo"] == "residente":
                print(f"Bienvenido {resultado['nombre']}")
                acceso_correcto()

                msg_residente = (
                    f"✅ Acceso residente: {resultado['nombre']} "
                    f"(Casa {vivienda_id})"
                )

                guardar_notificacion(msg_residente, vivienda_id)
                enviar_push_alerta(
                    "🏠 Acceso de Residente",
                    msg_residente,
                    vivienda_id
                )

                abrir_puerta()

                ruta_foto, nombre_foto = capturar_foto()
                url_foto = guardar_evidencia_local(ruta_foto, nombre_foto)
                guardar_evidencia_bd(
                    resultado["nombre"],
                    "Residente",
                    url_foto,
                    vivienda_id
                )
                print(f"📷 Evidencia: {url_foto}")

                guardar_historial(resultado["nombre"], "Residente", True)
                enviar_evento({
                    "evento": "acceso_residente",
                    "usuario": resultado["nombre"],
                    "vivienda_id": vivienda_id
                })

                apagar_leds()

            else:
                print("Bienvenido visitante")
                acceso_correcto()

                codigo_usado = resultado.get("codigo", codigo_ingresado)
                msg_visitante = (
                    f"✅ Acceso visitante con código temporal {codigo_usado} "
                    f"(Casa {vivienda_id})"
                )

                guardar_notificacion(msg_visitante, vivienda_id)
                enviar_push_alerta(
                    "🔑 Acceso de Visitante",
                    msg_visitante,
                    vivienda_id
                )

                abrir_puerta()

                ruta_foto, nombre_foto = capturar_foto()
                url_foto = guardar_evidencia_local(ruta_foto, nombre_foto)
                guardar_evidencia_bd(
                    f"Codigo temporal {codigo_usado}",
                    "Visitante",
                    url_foto,
                    vivienda_id
                )
                print(f"📷 Evidencia: {url_foto}")

                guardar_historial(
                    f"Codigo temporal {codigo_usado}",
                    "Visitante",
                    True
                )
                enviar_evento({
                    "evento": "acceso_visitante",
                    "codigo": codigo_usado,
                    "vivienda_id": vivienda_id
                })

                apagar_leds()

        else:
            casa_activa = obtener_casa_en_llamada()
            intentos_fallidos += 1
            ultimo_intento_fallido = time.time()
            motivo = resultado.get("motivo", "invalido")

            if motivo == "ya_utilizado":
                vivienda_codigo = resultado.get("vivienda_id", 0)
                vivienda_destino = casa_activa if casa_activa > 0 else vivienda_codigo
                extra_casa = (
                    f" [pase de Casa {vivienda_codigo}]"
                    if casa_activa > 0 and vivienda_codigo not in (0, casa_activa)
                    else ""
                )
                tipo_hist = "Código Ya Utilizado"
                titulo_push = "⚠️ Código temporal ya utilizado"
                msg_fallo = (
                    f"⚠️ Código temporal ya utilizado: {codigo_ingresado}{extra_casa} "
                    f"(Intento {intentos_fallidos}/3)"
                )
                evento_iot = "codigo_ya_utilizado"
                print("⚠️ Código temporal ya utilizado")
            elif motivo == "expirado":
                vivienda_codigo = resultado.get("vivienda_id", 0)
                vivienda_destino = casa_activa if casa_activa > 0 else vivienda_codigo
                extra_casa = (
                    f" [pase de Casa {vivienda_codigo}]"
                    if casa_activa > 0 and vivienda_codigo not in (0, casa_activa)
                    else ""
                )
                tipo_hist = "Código Expirado"
                titulo_push = "⏰ Código temporal expirado"
                msg_fallo = (
                    f"⏰ Código temporal expirado: {codigo_ingresado}{extra_casa} "
                    f"(Intento {intentos_fallidos}/3)"
                )
                evento_iot = "codigo_expirado"
                print("⏰ Código temporal expirado")
            else:
                vivienda_destino = casa_activa
                tipo_hist = "Intento Fallido"
                titulo_push = "⚠️ Intento de acceso inválido"
                msg_fallo = (
                    f"❌ Intento fallido ({intentos_fallidos}/3): "
                    f"código {codigo_ingresado}"
                )
                evento_iot = "acceso_fallido"
                print("❌ Código inválido")

            guardar_historial(codigo_ingresado, tipo_hist, False)
            if vivienda_destino > 0:
                guardar_notificacion(msg_fallo, vivienda_destino)
                enviar_push_alerta(
                    titulo_push,
                    msg_fallo,
                    vivienda_destino
                )

            enviar_evento({
                "evento": evento_iot,
                "codigo": codigo_ingresado,
                "intento": intentos_fallidos
            })

            acceso_incorrecto()
            print(f"Intento {intentos_fallidos}/3")

            if intentos_fallidos >= 3:
                bloqueado = True
                tiempo_bloqueo = time.time() + 30
                casa_bloqueo = obtener_casa_en_llamada()

                msg_bloqueo = (
                    "🚨 Sistema bloqueado por 30 segundos "
                    "debido a 3 intentos fallidos"
                )

                if casa_bloqueo > 0:
                    guardar_notificacion(msg_bloqueo, casa_bloqueo)
                    enviar_push_alerta(
                        "🚨 Alerta de Seguridad: Sistema Bloqueado",
                        msg_bloqueo,
                        casa_bloqueo
                    )

                enviar_evento({
                    "evento": "sistema_bloqueado",
                    "motivo": "3 intentos fallidos"
                })

                print("🚨 SISTEMA BLOQUEADO, REINTENTE EN 30 SEGUNDOS")

                while time.time() < tiempo_bloqueo:
                    led_rojo.toggle()
                    sleep(0.5)
                led_rojo.off()

                bloqueado = False
                intentos_fallidos = 0
                ultimo_intento_fallido = 0.0
                casa_llamada_actual = 0
                tiempo_llamada_actual = 0.0
                print("✅ Sistema desbloqueado")

        codigo_ingresado = ""

    # Timbre por vivienda (*)
    elif tecla == "*":
        if codigo_ingresado in ["1", "2"]:
            vivienda_id = int(codigo_ingresado)
            casa_llamada_actual = vivienda_id
            tiempo_llamada_actual = time.time()
            intentos_fallidos = 0
            ultimo_intento_fallido = 0.0

            guardar_historial(f"Solicitud Casa {vivienda_id}", "Timbre", True)
            guardar_notificacion(
                f"🔔 Alguien está llamando a la puerta de Casa {vivienda_id}",
                vivienda_id
            )
            enviar_evento({
                "evento": "timbre",
                "vivienda_id": vivienda_id
            })

            try:
                requests.post(
                    "http://localhost:8000/acceso/solicitar",
                    params={"vivienda_id": vivienda_id},
                    timeout=5
                )
                print(f"Push enviada a Casa {vivienda_id}")
            except Exception as e:
                print(f"Error enviando push: {e}")

            print(f"Timbre Casa {vivienda_id}")

        codigo_ingresado = ""

    # Acumular dígitos
    else:
        apagar_leds()
        codigo_ingresado += tecla
        print(codigo_ingresado)


# ==========================================
# BUCLE DE LECTURA DE MATRIZ 4x4
# ==========================================
print("Sistema iniciado")

try:
    while True:
        for i, row in enumerate(ROWS):
            GPIO.output(row, GPIO.LOW)

            for j, col in enumerate(COLS):
                if GPIO.input(col) == 0:
                    tecla = TECLAS[i][j]
                    procesar_tecla(tecla)

                    while GPIO.input(col) == 0:
                        sleep(0.01)

            GPIO.output(row, GPIO.HIGH)

        sleep(0.02)

except KeyboardInterrupt:
    GPIO.cleanup()