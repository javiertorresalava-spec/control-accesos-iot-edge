import RPi.GPIO as GPIO

GPIO.setmode(GPIO.BCM)

pines = [18,23,24,25,12,16,20,21]

for pin in pines:
    try:
        GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        print(f"GPIO {pin} OK")
    except Exception as e:
        print(f"GPIO {pin} ERROR:", e)

GPIO.cleanup()
