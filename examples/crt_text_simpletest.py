# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""The fast terminal, without glow: on DVI if the board has it, else on its built-in display."""

import sys

import supervisor

from adafruit_crt.text import TextCRT

screen = TextCRT(profile="TeleVideo 925")
screen.write(f"\x1b[1mTeleVideo 925\x1b[0m  {screen.cols}x{screen.rows}\r\n\r\n$ ")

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
