from gpiozero import LED
from time import sleep

verde = LED(26)
rojo = LED(19)

while True:

    verde.on()

    sleep(2)

    verde.off()

    rojo.on()

    sleep(2)

    rojo.off()
