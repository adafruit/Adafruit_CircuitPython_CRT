# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""
`adafruit_crt.terminal`
================================================================================

The 53x20 text terminal that draws glyphs into the phosphor bitmaps.
"""

import bitmaptools
import displayio
import terminalio

from ._config import CELL_H, CELL_W, COLS, ROWS, TH, TW

NORMAL_LEVEL = 192
BRIGHT_LEVEL = 255
INVERSE_LEVEL = 216
ROWS_PER_FLUSH = 6  # glow makes each row costly, so big changes take a few frames
BLINK = 0.5  # seconds per half cycle

_NORMAL, _BRIGHT, _INVERSE = 0, 1, 2
_TEXT, _ESC, _CSI = 0, 1, 2
_QUESTION = ord("?") - 32
_BLANK = bytes(COLS)  # glyph 0 is the space


def _make_sheet(ink, paper):
    # blit widens the 1-bit font to 8 bits (values 0 and 1), then recolour.
    font = terminalio.FONT.bitmap
    sheet = displayio.Bitmap(font.width, font.height, 256)
    bitmaptools.blit(sheet, font, 0, 0)
    bitmaptools.replace_color(sheet, 1, 2)  # 2 is unused by either colour
    if paper:
        bitmaptools.replace_color(sheet, 0, paper)
    bitmaptools.replace_color(sheet, 2, ink)
    return sheet


class Terminal:
    """A 53 by 20 character terminal. Get one from :attr:`adafruit_crt.CRT.terminal`.

    :meth:`write` understands ``\\r``, ``\\n`` (which also returns to the first
    column), backspace, tab, and these ANSI escape sequences:

    * ``ESC [ row ; col H`` or ``f``: move the cursor (counted from 1)
    * ``ESC [ n A``, ``B``, ``C``, ``D``: move the cursor up, down, right, left
    * ``ESC [ J``, ``1 J``, ``2 J``: erase below the cursor, above it, everything
    * ``ESC [ K``, ``1 K``, ``2 K``: erase to the end of the line, to its start, all of it
    * ``ESC [ 0 m``, ``1 m``, ``7 m``: plain, bright, inverse text
    * ``ESC [ ? 25 l`` and ``h``: hide and show the cursor

    Each sequence takes at most two numbers; any after the second are ignored.

    Writing only updates the character grid. The pixels follow in
    :meth:`adafruit_crt.CRT.update`, a few rows each frame, because every row's glow is
    worked out again when it changes.
    """

    def __init__(self, phosphor):
        self._phosphor = phosphor
        self._sheets = (
            _make_sheet(NORMAL_LEVEL, 0),
            _make_sheet(BRIGHT_LEVEL, 0),
            _make_sheet(0, INVERSE_LEVEL),
        )
        self._glyphs = [bytearray(COLS) for _ in range(ROWS)]
        self._attrs = [bytearray(COLS) for _ in range(ROWS)]
        self._dirty = [0] * ROWS  # 1: contents changed, 2: only its glow needs redoing
        self._next_row = 0
        self._unicode = {}  # code point -> glyph index
        self._bloom = 0.0
        self._cursor_on = True
        self._seen = None  # cursor position at the last _update_cursor
        self._blink_start = 0.0
        self._state = _TEXT
        self._params = [0, 0]
        self._parameter_count = 0
        self._private = False  # the sequence started ESC [ ?
        self.cursor_visible = True
        """False hides the cursor. ``ESC [ ? 25 l`` and ``ESC [ ? 25 h`` set it too."""
        self.clear()

    def clear(self):
        """Blank the screen, move the cursor to the top left and go back to plain text."""
        self._x = self._y = 0
        self._bold = self._inverse = False
        self._attr = _NORMAL
        self._state = _TEXT
        self._erase()

    def _erase(self):
        for row in range(ROWS):
            self._glyphs[row][:] = _BLANK
            self._attrs[row][:] = _BLANK
            self._dirty[row] = int(self._phosphor.ruled)
        self._scrolls = 0  # scrolls not yet applied to the bitmap
        self._drawn_x = self._drawn_y = -1  # cursor as it is in the bitmap
        self._phosphor.raw.fill(0)
        self._phosphor.text.fill(0)

    def write(self, s):
        """Put text on the screen at the cursor, acting on control characters."""
        for ch in s:
            c = ord(ch)
            if self._state != _TEXT:
                self._escape(c)
            elif c >= 32 and c != 127:
                self._put(c)
            elif c == 10:
                self._newline()
            elif c == 13:
                self._x = 0
            elif c == 8:
                if self._x:
                    self._x -= 1
            elif c == 9:
                self._x = min((self._x // 8 + 1) * 8, COLS - 1)
            elif c == 27:
                self._state = _ESC

    def _put(self, c):
        if self._x >= COLS:  # wrap is delayed until a character needs it
            self._newline()
        glyph = c - 32 if c < 127 else self._lookup(c)
        self._glyphs[self._y][self._x] = glyph
        self._attrs[self._y][self._x] = self._attr
        self._dirty[self._y] = 1
        self._x += 1

    def _lookup(self, c):
        glyph = self._unicode.get(c)
        if glyph is None:
            found = terminalio.FONT.get_glyph(c)
            glyph = found.tile_index if found else _QUESTION
            self._unicode[c] = glyph
        return glyph

    def _newline(self):
        self._x = 0
        if self._y < ROWS - 1:
            self._y += 1
            return
        # Rotate the row buffers; _flush() moves the pixels with one blit.
        for rows in (self._glyphs, self._attrs):
            row = rows.pop(0)
            row[:] = _BLANK
            rows.append(row)
        self._dirty.pop(0)
        self._dirty.append(1)
        if not self._dirty[0]:
            self._dirty[0] = 2  # the row it glowed into has gone
        self._scrolls += 1
        if self._drawn_y >= 0:
            self._drawn_y -= 1

    def _escape(self, c):
        if c == 27:
            self._state = _ESC
        elif self._state == _ESC:
            # Only CSI sequences are known; drop any other escape.
            self._state = _CSI if c == 91 else _TEXT
            self._params[0] = self._params[1] = 0
            self._parameter_count = 0
            self._private = False
        elif c == 63:  # ?
            self._private = True
        elif 48 <= c <= 57:
            if self._parameter_count < 2:
                value = self._params[self._parameter_count] * 10 + c - 48
                self._params[self._parameter_count] = min(value, 999)
        elif c == 59:
            if self._parameter_count == 0:
                self._parameter_count = 1
            else:
                self._parameter_count = 2  # more than two parameters: ignore the rest
        elif 64 <= c <= 126:
            self._state = _TEXT
            self._command(c)

    def _command(self, c):  # noqa: PLR0912
        first, second = self._params
        if self._private:
            if first == 25 and c in {104, 108}:  # ?25h shows the cursor, ?25l hides it
                self.cursor_visible = c == 104
            return
        step = max(first, 1)
        if c in {72, 102}:  # H, f
            self._y = min(max(first, 1), ROWS) - 1
            self._x = min(max(second, 1), COLS) - 1
        elif c == 65:  # A
            self._y = max(self._y - step, 0)
        elif c == 66:  # B
            self._y = min(self._y + step, ROWS - 1)
        elif c == 67:  # C
            self._x = min(self._x + step, COLS - 1)
        elif c == 68:  # D
            self._x = max(min(self._x, COLS - 1) - step, 0)
        elif c == 74:  # J
            if first == 2:
                self._erase()
            elif first == 1:
                for row in range(self._y):
                    self._blank(row, 0, COLS)
                self._blank(self._y, 0, min(self._x + 1, COLS))
            else:
                self._blank(self._y, min(self._x, COLS), COLS)
                for row in range(self._y + 1, ROWS):
                    self._blank(row, 0, COLS)
        elif c == 75:  # K
            if first == 1:
                self._blank(self._y, 0, min(self._x + 1, COLS))
            elif first == 2:
                self._blank(self._y, 0, COLS)
            else:
                self._blank(self._y, min(self._x, COLS), COLS)
        elif c == 109:  # m
            self._sgr(first)
            if self._parameter_count:
                self._sgr(second)

    def _blank(self, row, start, end):
        if start < end:
            self._glyphs[row][start:end] = _BLANK[start:end]
            self._attrs[row][start:end] = _BLANK[start:end]
            self._dirty[row] = 1

    def _sgr(self, n):
        if n == 0:
            self._bold = self._inverse = False
        elif n == 1:
            self._bold = True
        elif n == 7:
            self._inverse = True
        self._attr = _INVERSE if self._inverse else _BRIGHT if self._bold else _NORMAL

    def _set_bloom(self, x):
        """Change the glow and redraw every row."""
        self._bloom = x
        for row in range(ROWS):
            self._dirty[row] = 2
        self._flush(ROWS)

    def _update_cursor(self, t):
        """Set the blink phase; the next _flush() draws it."""
        seen = self._y * (COLS + 1) + self._x
        if seen != self._seen:  # stay solid while moving
            self._seen = seen
            self._blink_start = t
        self._cursor_on = int((t - self._blink_start) / BLINK) % 2 == 0

    def _flush(self, limit=ROWS_PER_FLUSH):  # noqa: PLR0912
        """Redraw up to ``limit`` changed rows; the rest follow on later calls."""
        if self._scrolls:
            if self._scrolls < ROWS:
                self._phosphor.fresh = (1 << ROWS) - 1  # every row moved
                # Upward overlap is safe: blit copies top to bottom when y < y1.
                for bitmap in (self._phosphor.raw, self._phosphor.text):
                    bitmaptools.blit(
                        bitmap, bitmap, 0, 0, x1=0, y1=self._scrolls * CELL_H, x2=TW, y2=TH
                    )
            self._scrolls = 0

        # The cursor is part of its row, so moving it redraws old and new rows
        # and the bloom is baked again from clean glyphs.
        if self._cursor_on and self.cursor_visible:
            x, y = min(self._x, COLS - 1), self._y
        else:
            x = y = -1
        if x != self._drawn_x or y != self._drawn_y:
            if self._drawn_y >= 0:
                self._dirty[self._drawn_y] = 1
            if y >= 0:
                self._dirty[y] = 1
            self._drawn_x, self._drawn_y = x, y

        # Carry on below the last row drawn, so no row waits forever.
        row = self._next_row
        for _ in range(ROWS):
            change = self._dirty[row]
            if change:
                self._dirty[row] = 0
                self._draw_row(row, x if row == y else -1)
                if change == 1 and self._bloom > 0:
                    # Glow reaches into the rows above and below.
                    for near in (row - 1, row + 1):
                        if 0 <= near < ROWS and not self._dirty[near]:
                            self._dirty[near] = 2
                limit -= 1
            row = (row + 1) % ROWS
            if limit <= 0:
                break
        self._next_row = row

    def _draw_row(self, row, cursor):
        text = self._phosphor.raw
        top = row * CELL_H
        bitmaptools.fill_region(text, 0, top, TW, top + CELL_H, 0)
        glyphs = self._glyphs[row]
        attrs = self._attrs[row]
        for col in range(COLS):
            glyph = glyphs[col]
            attr = attrs[col]
            if col == cursor:
                attr = _NORMAL if attr == _INVERSE else _INVERSE
            if glyph or attr == _INVERSE:
                left = glyph * CELL_W
                bitmaptools.blit(
                    text,
                    self._sheets[attr],
                    col * CELL_W,
                    top,
                    x1=left,
                    y1=0,
                    x2=left + CELL_W,
                    y2=CELL_H,
                )
        self._phosphor.bake_row(row, self._bloom)  # blank rows still catch glow from beside them
        self._phosphor.rule_row(row)
