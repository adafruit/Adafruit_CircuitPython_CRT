# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""The fast terminal on a Fruit Jam TouchDeck. Tap the screen for the next monitor."""

import time

import adafruit_ili9341
import adafruit_tsc2007
import board
import digitalio
import displayio
from fourwire import FourWire

from adafruit_crt.profiles import PROFILES
from adafruit_crt.text import TextCRT

displayio.release_displays()
bus = FourWire(
    board.SPI(), command=board.D7, chip_select=board.D6, reset=board.A1, baudrate=40_000_000
)
display = adafruit_ili9341.ILI9341(
    bus, width=320, height=240, backlight_pin=board.D10, auto_refresh=False
)
# The reset pin also restarts the touch chip, so set up touch after the display.
touch = adafruit_tsc2007.TSC2007(board.I2C(), irq=digitalio.DigitalInOut(board.A2))

index = 0
screen = TextCRT(display, profile=PROFILES[index])
screen.write(f"\x1b[1m{PROFILES[index]['name']}\x1b[0m\r\nTap for the next monitor\r\n$ ")

touched_at = time.monotonic()
was_touched = False
while True:
    touched = touch.touched
    # The pause skips the flicker of a finger landing or lifting.
    if touched and not was_touched and time.monotonic() - touched_at > 0.2:
        index = (index + 1) % len(PROFILES)
        screen.profile = PROFILES[index]
        screen.write(f"\x1b[1m{PROFILES[index]['name']}\x1b[0m\r\n$ ")
    if touched:
        touched_at = time.monotonic()
    was_touched = touched
    screen.update()
