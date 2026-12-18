# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Dial a bulletin board and watch its welcome arrive at 300 baud."""

import time

import adafruit_crt

BAUD = 300  # bits a second; ten bits make one character
SCRIPT = (
    "ATDT 555-0142\r\n",
    "\r\nCONNECT 300\r\n\r\n",
    "\x1b[1m*** THE GLOWING PHOSPHOR BBS ***\x1b[0m\r\n",
    "Node 1 of 2   Sysop: Ada\r\n\r\n",
    "[M]essages  [F]iles  [D]oors  [G]oodbye\r\n\r\n",
    "Command: ",
)

screen = adafruit_crt.CRT(profile="DEC VT100")
text = "".join(SCRIPT)
sent = 0
start = time.monotonic()
while True:
    # Write whatever the line speed has delivered since the last frame.
    due = min(len(text), int((time.monotonic() - start) * BAUD / 10))
    if due > sent:
        screen.write(text[sent:due])
        sent = due
    screen.update()
