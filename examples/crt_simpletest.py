# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Type on a USB keyboard or the serial console and watch it glow."""

import sys

import supervisor

import adafruit_crt

screen = adafruit_crt.CRT(profile="DEC VT220")
screen.write("\x1b[1mDEC VT220\x1b[0m  CircuitPython CRT\r\n\r\n$ ")

while True:
    while supervisor.runtime.serial_bytes_available:
        key = sys.stdin.read(1)
        if key == "\n":
            screen.write("\r\n$ ")
        elif key in {"\x7f", "\b"}:
            screen.write("\b \b")
        else:
            screen.write(key)
    screen.update()
