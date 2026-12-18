# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Log readings down the screen like a line printer feed; old lines scroll away."""

import gc
import time

import microcontroller

import adafruit_crt

screen = adafruit_crt.CRT(
    profile="Lear Siegler ADM-3A"
)  # long persistence: scrolling leaves trails
screen.write("\x1b[1m  TIME     CPU TEMP    FREE RAM\x1b[0m\r\n")

start = time.monotonic()
logged = 0.0
while True:
    now = time.monotonic() - start
    if now - logged >= 1.0:
        logged = now
        try:
            temp = f"{microcontroller.cpu.temperature:6.1f} C"
        except (AttributeError, TypeError, ValueError):
            temp = "    n/a "
        screen.write(f"{now:7.1f}   {temp}   {gc.mem_free():9d}\r\n")
    screen.update()
