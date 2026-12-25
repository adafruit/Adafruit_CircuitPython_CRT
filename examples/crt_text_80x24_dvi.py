# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""80 columns by 24 rows on 640x480 DVI, scrolling."""

import adafruit_crt
from adafruit_crt.text import TextCRT

display = adafruit_crt.make_display(640, 480)
screen = TextCRT(display, profile="DEC VT100", cols=80, rows=24)

count = 0
while True:
    count += 1
    screen.write(
        f"{count:5}  \x1b[1mbright\x1b[0m \x1b[7minverse\x1b[0m plain text, 80 columns\r\n"
    )
    screen.update()
