# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Seven 1993 terminals around a Slackware box, on a Fruit Jam over DVI.

Copy this folder's code.py and sessions.py to CIRCUITPY, with the adafruit_crt library
and adafruit_tlv320 in lib/.

Button 1: next monitor. Button 2: degauss. Button 3: power.
Type on a USB keyboard or the serial console to take over the screen.
"""

import sys

import board
import supervisor

import adafruit_crt

# The DVI framebuffer needs internal SRAM, so it comes before everything else.
screen = adafruit_crt.CRT(profile=adafruit_crt.PROFILES[0], power=False)

# pylint: disable=wrong-import-position
from sessions import Show

from adafruit_crt.sound import Sound

IDLE_TIME = 15  # seconds without a key before the show returns
REPORT_TIME = 5000  # ms between fps reports
KEYS_PER_FRAME = 32
PROMPT = "% "
CLEAR = "\x1b[0m\x1b[2J\x1b[H"
TICKS_MASK = (1 << 29) - 1


def make_buttons():
    try:
        import keypad  # noqa: PLC0415

        return keypad.Keys(
            (board.BUTTON1, board.BUTTON2, board.BUTTON3), value_when_pressed=False, pull=True
        )
    except (ImportError, AttributeError, ValueError):
        return None


class Demo:
    def __init__(self):
        self.sound = Sound()
        self.show = Show(screen.terminal, self.sound)
        self.buttons = make_buttons()
        self.index = 0
        self.stay_off = False
        self.typing = False
        self.typed_at = 0.0
        self.typed = 0  # characters since the prompt
        self.escape = ""
        self.t = 0.0
        self.switch_on()

    def switch_on(self):
        self.stay_off = False
        self.typing = False
        self.sound.thunk()
        self.sound.hum(True)
        screen.power_on()
        self.show.start(screen.profile)

    def next_profile(self):
        self.index = (self.index + 1) % len(adafruit_crt.PROFILES)
        self.stay_off = False
        if screen.is_on:
            self.sound.hum(False)
            self.sound.thunk()
            screen.power_off()

    def degauss(self):
        if screen.is_on and not screen.busy:
            self.sound.thunk()
            screen.degauss()

    def toggle_power(self):
        if screen.is_on:
            self.stay_off = True
            self.sound.hum(False)
            self.sound.thunk()
            screen.power_off()
        else:
            self.stay_off = not self.stay_off

    def read_buttons(self):
        event = self.buttons.events.get() if self.buttons else None
        if event and event.pressed:
            (self.next_profile, self.degauss, self.toggle_power)[event.key_number]()

    def read_keyboard(self):
        for _ in range(KEYS_PER_FRAME):
            if not supervisor.runtime.serial_bytes_available:
                break
            try:
                key = sys.stdin.read(1)
            except UnicodeError:  # line noise on the serial port
                continue
            if screen.is_on:
                self.key_pressed(key)

    def key_pressed(self, key):
        # Arrow and function keys arrive as ESC [ ... letter or ESC O letter: ignore them.
        if key == "\x1b":
            self.escape = key
            return
        if self.escape == "\x1b":
            self.escape = key if key in "[O" else ""
            if self.escape:
                return
        elif self.escape:
            if key.isalpha() or key == "~":
                self.escape = ""
            return
        if not self.typing:
            self.typing = True
            self.typed = 0
            screen.write(CLEAR + PROMPT)
        self.typed_at = self.t
        self.sound.click()
        if key in {"\x7f", "\b"}:
            if self.typed:  # never erase the prompt
                self.typed -= 1
                screen.write("\b \b")
        elif key == "\n":  # stdin turns Enter's \r into \n
            self.typed = 0
            screen.write("\r\n" + PROMPT)
        elif key >= " ":
            self.typed += 1
            screen.write(key)

    def run_show(self):
        if self.typing:
            if self.t - self.typed_at < IDLE_TIME:
                return
            self.typing = False
            self.show.start(screen.profile)
        event = self.show.update(self.t)
        if event == "next":
            self.next_profile()
        elif event == "degauss":
            self.degauss()
        elif event == "bell":
            self.sound.bell()
        elif event == "glitch":
            self.sound.thunk()
            screen.glitch(0.8)

    def frame(self):
        self.read_buttons()
        self.read_keyboard()
        if not screen.is_on and not screen.busy:
            if self.stay_off:
                return
            # Dark after a power off: dress the tube as the next monitor and switch on.
            screen.profile = adafruit_crt.PROFILES[self.index]
            self.t = 0.0
            self.switch_on()
        if screen.is_on:
            self.run_show()
        self.t += screen.update()


demo = Demo()
print("CRT demo ready")

reported = supervisor.ticks_ms()
frames = 0
while True:
    demo.frame()
    frames += 1
    now = supervisor.ticks_ms()
    elapsed = (now - reported) & TICKS_MASK
    if elapsed >= REPORT_TIME:
        print("{:.1f} fps, {}".format(frames * 1000 / elapsed, screen.profile["name"]))
        reported = now
        frames = 0
