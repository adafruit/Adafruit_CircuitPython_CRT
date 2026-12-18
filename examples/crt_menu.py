# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""A menu with an inverse-video bar; arrow keys on a USB keyboard or the console move it."""

import sys

import supervisor

import adafruit_crt

ITEMS = ("Play rogue", "Read mail", "Edit hello.c", "Degauss", "Log out")

screen = adafruit_crt.CRT(profile="DEC VT220")
screen.write("\x1b[?25l\x1b[2;4H\x1b[1mMAIN MENU\x1b[0m")
choice = 0
escape = ""


def draw():
    for i, item in enumerate(ITEMS):
        mark = "\x1b[7m" if i == choice else ""
        screen.write(f"\x1b[{4 + i};4H{mark} {item:<16}\x1b[0m")


draw()
while True:
    while supervisor.runtime.serial_bytes_available:
        key = sys.stdin.read(1)
        escape = escape + key if escape or key == "\x1b" else ""
        if escape in {"\x1b[A", "\x1b[B"}:
            choice = (choice + (1 if escape[-1] == "B" else -1)) % len(ITEMS)
            escape = ""
            draw()
        elif len(escape) >= 3:
            escape = ""
        elif key == "\n" and not escape:
            if ITEMS[choice] == "Degauss":
                screen.degauss()
            screen.write(f"\x1b[11;4H\x1b[K> {ITEMS[choice]}")
    screen.update()
