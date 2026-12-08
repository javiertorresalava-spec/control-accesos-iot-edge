import RPi.GPIO as GPIO
from gpiozero import OutputDevice
from time import sleep

relay = OutputDevice(
    17,
    active_high=True
)

codigo_ingresado = ""

ROWS = [18, 23, 24, 25]
COLS = [12, 16, 20, 21]

GPIO.setmode(GPIO.BCM)

for row in ROWS:
    GPIO.setup(row, GPIO.OUT)
    GPIO.output(row, GPIO.HIGH)

for col in COLS:
    GPIO.setup(
        col,
        GPIO.IN,
        pull_up_down=GPIO.PUD_UP
    )

TECLAS = [
    ['1','2','3','A'],
    ['4','5','6','B'],
    ['7','8','9','C'],
    ['*','0','#','D']
]

def abrir_puerta():

    print("✅ ABRIENDO PUERTA")

    relay.on()

    sleep(5)

    relay.off()

def procesar_tecla(tecla):

    global codigo_ingresado

    if tecla == "#":

        print(
            f"Código ingresado: {codigo_ingresado}"
        )

        if codigo_ingresado == "1234":

            abrir_puerta()

        else:

            print(
                "❌ Código incorrecto"
            )

        codigo_ingresado = ""

    elif tecla == "*":

        codigo_ingresado = ""

        print(
            "🗑 Código borrado"
        )

    else:

        codigo_ingresado += tecla

        print(
            codigo_ingresado
        )

print("Sistema iniciado")

try:

    while True:

        for i, row in enumerate(ROWS):

            GPIO.output(row, GPIO.LOW)

            for j, col in enumerate(COLS):

                if GPIO.input(col) == 0:

                    tecla = TECLAS[i][j]

                    procesar_tecla(
                        tecla
                    )

                    while GPIO.input(col) == 0:
                        sleep(0.01)

            GPIO.output(
                row,
                GPIO.HIGH
            )

        sleep(0.02)

except KeyboardInterrupt:

    GPIO.cleanup()
