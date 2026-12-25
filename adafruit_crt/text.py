# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""
`adafruit_crt.text`
================================================================================

The CRT terminal without a copy of the picture in memory: phosphor colours,
scanlines and the glow line, but no glow around the text and no fading.
"""

import displayio
import supervisor
import terminalio
import vectorio

from . import _MAX_STEP, _TICKS_MASK, _TIME_WRAP, make_display
from ._config import Geometry
from ._glyphs import INVERSE, NORMAL, GlyphSheet
from ._grid import Grid
from .profiles import PROFILES, find_profile, ramp

# Palette slots. The dim ones are for the darker scan lines.
_BG, _TEXT, _TEXT_DIM, _BRIGHT, _BRIGHT_DIM, _BG_DIM = range(6)
_INKS = (  # (ink, paper) on even and odd pixel rows: plain, bright, inverse
    ((_TEXT, _BG), (_TEXT_DIM, _BG_DIM)),
    ((_BRIGHT, _BG), (_BRIGHT_DIM, _BG_DIM)),
    ((_BG, _TEXT), (_BG_DIM, _TEXT_DIM)),
)
_NORMAL_LEVEL, _BRIGHT_LEVEL = 192, 255  # of the 256 colours from ramp()
_DIM = 0.4  # how much darker the odd lines get when a profile's scanlines are 1.0
_GLOW_PERIOD = 6.0  # seconds for the glow line to cross the screen


class TextCRT(Grid):
    """A CRT-coloured terminal that keeps no copy of the picture.

    :param display: the display; None uses :func:`adafruit_crt.make_display`
    :param profile: the look, a profile dict or the name of a built-in one
    :param dict effects: switch off ``scanlines`` or ``glowline``, for example
        ``{"glowline": False}``
    :param font: a fixed-width font, for example one from ``adafruit_bitmap_font``.
        None uses ``terminalio.FONT``.
    :param int cols: characters in a row; None fits as many as the display holds
    :param int rows: rows of text; None fits as many as the display holds
    :param int scale: how many display pixels wide and high to draw each dot

    :meth:`write` takes the same text and escape sequences as
    :class:`~adafruit_crt.terminal.Terminal`. displayio draws the characters straight
    from a small sheet of glyphs, and only the changed ones are sent to the display.

    The sheet holds 255 glyphs. A bright or inverse character counts as its own glyph.
    If more are on the screen at once, the extra ones show as spaces.

    .. code-block:: python

        import board
        from adafruit_crt.text import TextCRT

        screen = TextCRT(board.DISPLAY, profile="TeleVideo 925")
        screen.write("Hello from 1982\\r\\n$ ")
        while True:
            screen.update()
    """

    def __init__(  # noqa: PLR0913, PLR0917
        self,
        display=None,
        profile=None,
        effects=None,
        font=None,
        cols=None,
        rows=None,
        scale=1,
    ):
        if display is None:
            display = make_display()
        self._effects = {"scanlines": True, "glowline": True}
        if effects:
            for key, value in effects.items():
                if key not in self._effects:
                    raise ValueError("unknown effect: " + key)
                self._effects[key] = bool(value)
        font = font or terminalio.FONT
        geo = Geometry(display, font, cols, rows, scale)
        # Six colours fit in 4 bits, but displayio draws 8-bit pixels twice as fast.
        super().__init__(geo.cols, geo.rows, GlyphSheet(font, 256, _INKS))
        # A new glyph changes the sheet, which repaints the whole screen, so draw the
        # common ones now: ASCII, plain and as it looks under the cursor.
        for code in range(33, 127):
            self._sheet.slot(code, NORMAL)
            self._sheet.slot(code, INVERSE)
        self.display = display
        """The display the text is drawn on."""

        # Normal, then two brighter ones for the glow line.
        self._palettes = [displayio.Palette(6) for _ in range(3)]
        self.group = displayio.Group(scale=scale)
        """The displayio Group with the whole picture, shown on :attr:`display`."""
        self.group.append(
            vectorio.Rectangle(pixel_shader=self._palettes[0], width=geo.w, height=geo.h, x=0, y=0)
        )
        text = displayio.Group(x=geo.tx, y=geo.ty)
        self.group.append(text)
        # One TileGrid for each row, so the glow line can brighten a row by itself.
        self._lines = []
        for row in range(geo.rows):
            line = displayio.TileGrid(
                self._sheet.bitmap,
                pixel_shader=self._palettes[0],
                width=geo.cols,
                height=1,
                tile_width=geo.cell_w,
                tile_height=geo.cell_h,
                y=row * geo.cell_h,
            )
            self._lines.append(line)
            text.append(line)
        self._shown = [bytearray(geo.cols) for _ in range(geo.rows)]  # tiles set in _lines
        self._levels = bytearray(geo.rows)  # palette set in _lines
        self._t = 0.0
        self._last = supervisor.ticks_ms()
        self.profile = PROFILES[2] if profile is None else profile
        display.root_group = self.group

    @property
    def profile(self):
        """The current look, as a dict. Set it to a dict or a built-in name. The text stays."""
        return self._profile

    @profile.setter
    def profile(self, value):
        if isinstance(value, str):
            value = find_profile(value)
        self._profile = value
        lines = value["scanlines"] if self._effects["scanlines"] else 0
        dim = 1 - _DIM * min(lines, 1.0)
        fg = value["fg"]
        colors = ramp(fg, value["bg"])
        text, bright = colors[_NORMAL_LEVEL], colors[_BRIGHT_LEVEL]
        for level, palette in enumerate(self._palettes):
            gain, lift = 1 + 0.08 * level, 0.03 * level
            for slot, color, share in (
                (_BG, colors[0], 1),
                (_BG_DIM, colors[0], dim),
                (_TEXT, text, 1),
                (_TEXT_DIM, text, dim),
                (_BRIGHT, bright, 1),
                (_BRIGHT_DIM, bright, dim),
            ):
                out = 0
                for shift in (16, 8, 0):
                    part = ((color >> shift) & 255) * gain + ((fg >> shift) & 255) * lift
                    out |= min(int(part * share), 255) << shift
                palette[slot] = out

    def _flush(self):
        if self._scrolls:
            # The rows stay put and get new tiles. Moving them would repaint each one twice.
            self._scrolls = 0
            for row in range(self.rows):
                self._dirty[row] = 1
        x, y = self._place_cursor()
        for row in range(self.rows):
            if not self._dirty[row]:
                continue
            self._dirty[row] = 0
            line, shown, cells = self._lines[row], self._shown[row], self._cells[row]
            for col in range(self.cols):
                slot = cells[col]
                if row == y and col == x:
                    slot = self._cursor_slot(slot)
                if slot != shown[col]:
                    shown[col] = slot
                    line[col] = slot

    def _move_glow_line(self):
        glow = self._profile["glowline"] if self._effects["glowline"] else 0
        # Starts and ends off the screen.
        centre = int((self._t % _GLOW_PERIOD) / _GLOW_PERIOD * (self.rows + 4)) - 2
        for row in range(self.rows):
            level = max(2 - abs(row - centre), 0) if glow else 0
            if level != self._levels[row]:
                self._levels[row] = level
                self._lines[row].pixel_shader = self._palettes[level]

    def update(self, dt=None):
        """Blink the cursor, move the glow line and show the text written so far.

        :param float dt: the seconds to advance. None uses the time since the last call.
        :return: the seconds it advanced.
        :rtype: float
        """
        now = supervisor.ticks_ms()
        if dt is None:
            dt = min(((now - self._last) & _TICKS_MASK) / 1000, _MAX_STEP)
        self._last = now
        self._t = (self._t + dt) % _TIME_WRAP
        self._update_cursor(self._t)
        self._flush()
        self._move_glow_line()
        if not self.display.auto_refresh:
            self.display.refresh()
        return dt
