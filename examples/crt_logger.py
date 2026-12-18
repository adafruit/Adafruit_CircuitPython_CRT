# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Log readings down the screen like a line printer feed; old lines scroll away."""

import gc
import time

import microcontroller

import adafruit_crt

# The ADM-3A's long persistence leaves trails as the lines scroll.
screen = adafruit_crt.CRT(profile="Lear Siegler ADM-3A")
screen.write("\x1b[1m  TIME     CPU TEMP    FREE RAM\x1b[0m\r\n")

start = time.monotonic()
logged = 0.0
while True:
    now = time.monotonic() - start
    if now - logged >= 1.0:
        logged = now
        celsius = microcontroller.cpu.temperature
        temperature = "    n/a " if celsius is None else f"{celsius:6.1f} C"
        screen.write(f"{now:7.1f}   {temperature}   {gc.mem_free():9d}\r\n")
    screen.update()
