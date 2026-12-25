# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""The fast terminal on an external ILI9341 SPI display. Change the pins to match your wiring."""

import board
import displayio
from fourwire import FourWire

import adafruit_ili9341
from adafruit_crt.text import TextCRT

displayio.release_displays()
bus = FourWire(
    board.SPI(), command=board.D10, chip_select=board.D9, reset=board.D6, baudrate=40_000_000
)
display = adafruit_ili9341.ILI9341(bus, width=320, height=240, auto_refresh=False)

screen = TextCRT(display, profile="DEC VT220")
screen.write("Hello over SPI\r\n$ ")

while True:
    screen.update()
