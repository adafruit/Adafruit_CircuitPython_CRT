# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Switch through the built-in monitors, plus one made up here, every 6 seconds."""

import time

import adafruit_crt

LOOKS = list(adafruit_crt.PROFILES) + [
    adafruit_crt.make_profile(
        "Plasma orange", 0xFF6020, bloom=0.7, burnin=0.6, flicker=0.05, glowline=0.2, scanlines=0.3
    ),
]

screen = adafruit_crt.CRT(profile=LOOKS[0])
index = 0
written = False
changed_at = time.monotonic()

while True:
    # switch_to() powers off, loads the look and powers on; the text goes with it,
    # so write once the new look is on the screen.
    if not written and screen.is_on and screen.profile["name"] == LOOKS[index]["name"]:
        p = screen.profile
        screen.write(f"\x1b[1m{p['name']}\x1b[0m\r\n\r\n")
        screen.write(
            f"bloom {p['bloom']:.2f}  burn-in {p['burnin']:.2f}  "
            f"scanlines {p['scanlines']:.2f}\r\n\r\n"
        )
        screen.write("The quick brown fox jumps over the lazy dog.\r\n$ ")
        written = True
    if time.monotonic() - changed_at > 6 and not screen.busy:
        index = (index + 1) % len(LOOKS)
        screen.switch_to(LOOKS[index])
        written = False
        changed_at = time.monotonic()
    screen.update()
