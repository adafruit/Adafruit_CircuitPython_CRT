# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""A big glowing clock drawn with inverse-video blocks and cursor moves."""

import time

import adafruit_crt

# 3x5 digits; each lit cell is drawn two columns wide.
DIGITS = (
    "111101101101111",
    "010110010010111",
    "111001111100111",
    "111001111001111",
    "101101111001001",
    "111100111001111",
    "111100111101111",
    "111001001001001",
    "111101111101111",
    "111101111001111",
)
COLON = "000010000010000"

screen = adafruit_crt.CRT(profile="TeleVideo 925")
screen.write("\x1b[?25l")  # hide the cursor


def big(glyph, row, col):
    for y in range(5):
        cells = glyph[y * 3 : y * 3 + 3]
        line = "".join("\x1b[7m  \x1b[0m" if c == "1" else "  " for c in cells)
        screen.write(f"\x1b[{row + y};{col}H{line}")


shown = None
while True:
    now = time.localtime()
    if now.tm_sec != shown:
        shown = now.tm_sec
        text = f"{now.tm_hour:02d}:{now.tm_min:02d}:{now.tm_sec:02d}"
        col = 2
        for ch in text:
            big(COLON if ch == ":" else DIGITS[int(ch)], 7, col)
            col += 7 if ch != ":" else 5
        screen.write(f"\x1b[14;3H\x1b[K{now.tm_year}-{now.tm_mon:02d}-{now.tm_mday:02d}")
    screen.update()
