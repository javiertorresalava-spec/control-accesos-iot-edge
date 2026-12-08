import RPi.GPIO as GPIO
from time import sleep

ROWS = [18, 23, 24, 25]
COLS = [12, 16, 20, 21]

GPIO.setmode(GPIO.BCM)

for row in ROWS:
    GPIO.setup(row, GPIO.OUT)
    GPIO.output(row, GPIO.HIGH)

for col in COLS:
    GPIO.setup(col, GPIO.IN, pull_up_down=GPIO.PUD_UP)

TECLAS = [
    ['1','2','3','A'],
    ['4','5','6','B'],
    ['7','8','9','C'],
    ['*','0','#','D']
]

try:

    print("Esperando teclas...")

    while True:

        for i, row in enumerate(ROWS):

            GPIO.output(row, GPIO.LOW)

            for j, col in enumerate(COLS):

                if GPIO.input(col) == 0:

                    print(
                        "Tecla:",
                        TECLAS[i][j]
                    )

                    while GPIO.input(col) == 0:
                        sleep(0.01)

            GPIO.output(row, GPIO.HIGH)

        sleep(0.02)

except KeyboardInterrupt:

    GPIO.cleanup()
