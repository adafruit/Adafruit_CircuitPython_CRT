# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""
`adafruit_crt`
================================================================================

A text terminal with a simulated CRT picture. You write text to it, and it draws
the text as graphics on a DVI, SPI or other display.

* :class:`CRT` has it all: phosphor glow and persistence, scanlines, flicker, the
  glow line of the scanning beam, and the power on, power off and degauss
  animations. It keeps three copies of the picture in memory.
* :class:`adafruit_crt.text.TextCRT` draws the same text and colours with
  scanlines but no glow or fade. It keeps no copy of the picture, so it is fast
  and fits boards without PSRAM.

* Author(s): Mikey Sklar

Implementation Notes
--------------------

**Hardware:**

* :class:`CRT`: a board with PSRAM, such as the Adafruit Fruit Jam or an ESP32-S3
* ``TextCRT``: any RP2040, RP2350, ESP32-S2 or ESP32-S3 board with a display

**Software and Dependencies:**

* Adafruit CircuitPython 11 or later: https://circuitpython.org/downloads

The text grid fills the display. With the built-in 6x12 font that is 53 columns by
20 rows on 320x240.
"""

import gc
import os

import board
import displayio
import supervisor
import terminalio
import vectorio

from ._config import COLS, EFFECTS, ROWS, Geometry
from .profiles import LEVELS, PROFILES, find_profile, make_profile

__version__ = "0.0.0+auto.0"
__repo__ = "https://github.com/adafruit/Adafruit_CircuitPython_CRT.git"

__all__ = [
    "COLS",
    "CRT",
    "LEVELS",
    "PROFILES",
    "ROWS",
    "find_profile",
    "make_display",
    "make_profile",
]

_TICKS_MASK = (1 << 29) - 1  # supervisor.ticks_ms() wraps here
_MAX_STEP = 0.25  # longest time step after a stall, in seconds
_LIT_AFTER = 0.6  # seconds after power on when the picture reaches the glare
_ON, _CLOSING, _DARK = 0, 1, 2
_TIME_WRAP = 3600.0  # seconds; keeps the float clock precise on a long run


def make_display(width=320, height=240, color_depth=None):
    """Start DVI on the board's DVI pins and return the display.

    :param int width: 320 or 640 pixels
    :param int height: 240 or 480 pixels
    :param int color_depth: bits per pixel; None picks 16 for 320x240 and 8 for
        640x480. The RP2040 has no colour at 640x480 and gets 2 bits, four greys.

    Call it before anything else allocates memory: the framebuffer needs
    internal SRAM. On a board without DVI it returns ``board.DISPLAY``.
    """
    try:
        import picodvi  # noqa: PLC0415
        from framebufferio import FramebufferDisplay  # noqa: PLC0415

        pins = {
            "clk_dp": board.CKP,
            "clk_dn": board.CKN,
            "red_dp": board.D0P,
            "red_dn": board.D0N,
            "green_dp": board.D1P,
            "green_dn": board.D1N,
            "blue_dp": board.D2P,
            "blue_dn": board.D2N,
        }
    except (ImportError, AttributeError):
        board.DISPLAY.auto_refresh = False
        return board.DISPLAY
    displayio.release_displays()
    if color_depth is None:
        if width <= 400:
            color_depth = 16
        else:
            color_depth = 2 if "rp2040" in os.uname().machine else 8
    framebuffer = picodvi.Framebuffer(width, height, color_depth=color_depth, **pins)
    display = FramebufferDisplay(framebuffer, auto_refresh=False)
    supervisor.runtime.display = display  # keeps errors visible after code.py ends
    return display


class CRT:
    """A CRT terminal on a display.

    :param display: the display, with ``auto_refresh`` off; None uses :func:`make_display`
    :param profile: the look, a profile dict or the name of a built-in one
    :param dict effects: switch effects off for speed, for example ``{"bloom": False}``.
        Keys: bloom, burnin, scanlines, flicker, glowline, noise, jitter, hsync,
        glass, vignette. ``glass`` needs a 320x240 picture.
    :param bool power: True runs the power-on animation, False starts dark
    :param font: a fixed-width font, for example one from ``adafruit_bitmap_font``.
        None uses ``terminalio.FONT``.
    :param int cols: characters in a row; None fits as many as the display holds
    :param int rows: rows of text; None fits as many as the display holds
    :param int scale: how many display pixels wide and high to draw each dot

    Write text with :meth:`write`, and call :meth:`update` as often as you can:
    it moves the beam, fades the phosphor and draws the frame. Nothing reaches
    the screen without it.

    .. code-block:: python

        import adafruit_crt

        screen = adafruit_crt.CRT(profile="DEC VT220")
        screen.write("Hello from 1983\\r\\n$ ")
        while True:
            screen.update()
    """

    def __init__(  # noqa: PLR0913, PLR0917
        self,
        display=None,
        profile=None,
        effects=None,
        power=True,
        font=None,
        cols=None,
        rows=None,
        scale=1,
    ):
        if display is None:
            display = make_display()
        font = font or terminalio.FONT
        geometry = Geometry(display, font, cols, rows, scale)
        self._effects = dict(EFFECTS)
        if effects:
            for key, value in effects.items():
                if key not in EFFECTS:
                    raise ValueError("unknown effect: " + key)
                self._effects[key] = bool(value)
        if self._effects["glass"] and (geometry.w, geometry.h) != (320, 240):
            raise ValueError("glass needs a 320x240 picture")
        # Imported here, after make_display(), so DVI gets its internal SRAM first.
        from ._glass import Glass  # noqa: PLC0415
        from ._noise import Noise  # noqa: PLC0415
        from ._phosphor import Phosphor  # noqa: PLC0415
        from ._power import Power  # noqa: PLC0415
        from ._scan import Scan  # noqa: PLC0415
        from .terminal import Terminal  # noqa: PLC0415

        self.display = display
        """The display the CRT draws on."""
        self._phosphor = Phosphor(geometry, self._effects)
        self.terminal = Terminal(self._phosphor, geometry, font)
        """The :class:`~adafruit_crt.terminal.Terminal` holding the text."""
        self._scan = Scan(geometry, self._phosphor, self._effects)
        self._noise = Noise(geometry)
        self._glass = Glass() if self._effects["glass"] else None

        # Shows wherever the picture does not reach.
        self._backdrop = displayio.Palette(1)
        root = displayio.Group(scale=scale)
        self._power = Power(geometry, self._noise)
        root.append(
            vectorio.Rectangle(
                pixel_shader=self._backdrop, width=geometry.w, height=geometry.h, x=0, y=0
            )
        )
        root.append(self._scan.group)
        root.append(self._noise.group)
        root.append(self._power.group)
        if self._glass:
            root.append(self._glass.group)
        self.group = root
        """The displayio Group with the whole picture, shown on :attr:`display`."""
        display.root_group = root

        self._profile = None
        self._next = None  # profile to load once the tube is dark
        self._state = _DARK
        self._lit = False
        self._busy = False
        self._t = 0.0  # seconds since power on
        self._last = supervisor.ticks_ms()
        self._loaded = False
        self.profile = PROFILES[2] if profile is None else profile
        if power:
            self.power_on()

    # --- the look ---

    @property
    def profile(self):
        """The current look, as a dict. Set it to a dict or a built-in name.

        Setting it changes the look at once, without an animation, and clears
        the text. Use :meth:`switch_to` for the off-and-on change of a real monitor.
        """
        return self._profile

    @profile.setter
    def profile(self, value):
        if isinstance(value, str):
            value = find_profile(value)
        profile = dict(value)
        for name in ("noise", "jitter", "hsync"):
            if not self._effects[name]:
                profile[name] = 0
        self._profile = profile
        self._scan.set_profile(profile)
        self._backdrop[0] = self._scan.edge
        self._light_glass(self._lit)
        self._noise.set_profile(profile)
        self._noise.group.hidden = not profile["noise"]
        self.terminal.clear()
        self._phosphor.clear()
        self.terminal._set_bloom(profile["bloom"])  # also bakes the new scanlines
        self._loaded = True
        gc.collect()

    def switch_to(self, value):
        """Power off, change to profile ``value``, and power on again.

        While the tube is already closing, ``value`` replaces the profile it will load.
        """
        if self._state == _CLOSING:
            self._next = value
        elif self._state == _ON:
            self._next = value
            self.power_off()
        else:
            self.profile = value
            self.power_on()

    def _light_glass(self, lit):
        self._lit = lit
        if self._glass:
            profile = self._profile
            self._glass.set_profile(
                profile if lit else {"frame": profile["frame"], "fg": profile["fg"], "bg": 0}
            )

    # --- the switches ---

    @property
    def is_on(self):
        """True from :meth:`power_on` until :meth:`power_off` starts."""
        return self._state == _ON

    @property
    def busy(self):
        """True while a power or degauss animation is running."""
        return self._busy or self._state == _CLOSING

    def power_on(self):
        """Switch on: a line grows into the picture. The text is kept."""
        if self._state == _ON:
            return
        self._next = None
        self._t = 0.0
        self._state = _ON
        self._busy = True
        self._power.on(self._t)

    def power_off(self):
        """Switch off: the picture collapses to a line and a fading dot."""
        if self._state != _ON:
            return
        self._state = _CLOSING
        self._light_glass(False)
        self._power.off(self._t)

    def degauss(self):
        """Wobble the colours the way the degauss coil does. Ignored while busy."""
        if self._state == _ON and not self.busy:
            self._power.degauss(self._t)

    def glitch(self, seconds=0.8):
        """Tear the picture sideways for a moment, like a sync fault.

        :param float seconds: how long the picture tears.

        Only visible when the ``hsync`` effect is on.
        """
        if self._effects["hsync"]:
            self._noise.burst(seconds)

    # --- text ---

    def write(self, text):
        """Write text to the terminal. Same as ``terminal.write``."""
        self.terminal.write(text)

    def clear(self):
        """Blank the text and home the cursor."""
        self.terminal.clear()

    # --- the frame ---

    def update(self, dt=None):
        """Advance the picture in time and draw one frame.

        :param float dt: the seconds to advance. None uses the time since the last call.
        :return: the seconds it advanced, 0 on the first frame after a profile change.
        :rtype: float
        """
        now = supervisor.ticks_ms()
        if dt is None:
            dt = min(((now - self._last) & _TICKS_MASK) / 1000, _MAX_STEP)
        self._last = now
        if self._loaded:
            dt = 0  # do not count the time spent setting up
            self._loaded = False
        self._t += dt
        t = self._t
        profile = self._profile
        if self._state == _DARK:
            return dt
        if t > _TIME_WRAP and not self.busy:
            self._t = t = t - _TIME_WRAP
        if self._state == _ON and not self._lit and t > _LIT_AFTER:
            self._light_glass(True)
        terminal = self.terminal
        terminal._update_cursor(t)
        terminal._flush()
        self._phosphor.step(dt, profile["burnin"])
        offsets = self._noise.update(t, dt, profile)
        self._busy = self._power.update(t)  # adds the degauss wobble to offsets
        self._scan.update(t, profile, offsets)
        self.display.refresh()
        if self._state == _CLOSING and not self._busy:
            self._state = _DARK
            if self._next is not None:
                self.profile, self._next = self._next, None
                self.power_on()
        return dt
