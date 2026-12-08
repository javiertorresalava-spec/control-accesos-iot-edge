from pad4pi import rpi_gpio
from signal import pause

KEYPAD = [
    ["1","2","3","A"],
    ["4","5","6","B"],
    ["7","8","9","C"],
    ["*","0","#","D"]
]

ROW_PINS = [18, 23, 24, 25]
COL_PINS = [12, 16, 20, 21]

factory = rpi_gpio.KeypadFactory()

keypad = factory.create_keypad(
    keypad=KEYPAD,
    row_pins=ROW_PINS,
    col_pins=COL_PINS
)

def print_key(key):
    print("Tecla:", key)

keypad.registerKeyPressHandler(
    print_key
)

print("Esperando teclas...")
pause()
