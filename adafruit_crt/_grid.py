# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""The character grid: cursor, scrolling and ANSI escapes, but no drawing."""

from ._glyphs import BRIGHT, INVERSE, NORMAL

BLINK = 0.5  # seconds per half cycle
_TEXT, _ESC, _CSI = 0, 1, 2


class Grid:
    """What :class:`~adafruit_crt.terminal.Terminal` and
    :class:`~adafruit_crt.text.TextCRT` share. A subclass draws the changed rows."""

    def __init__(self, cols, rows, sheet):
        self.cols = cols
        """Characters in a row."""
        self.rows = rows
        """Rows of text."""
        self._sheet = sheet
        self._cells = [bytearray(cols) for _ in range(rows)]  # a glyph slot for each character
        self._blank_row = bytes(cols)  # slot 0 is the space
        self._dirty = [0] * rows  # 1: contents changed, 2: only its glow needs redoing
        self._scrolls = 0  # scrolls not yet drawn
        self._x = self._y = 0
        self._cursor_on = True
        self._seen = None  # cursor position at the last _update_cursor
        self._blink_start = 0.0
        self._drawn_x = self._drawn_y = -1  # cursor as it is on the screen
        self._cursor_cell = bytearray(1)  # the slot drawn there
        self._bold = self._inverse = False
        self._attr = NORMAL
        self._state = _TEXT
        self._params = [0, 0]
        self._parameter_count = 0
        self._private = False  # the sequence started ESC [ ?
        self.cursor_visible = True
        """False hides the cursor. ``ESC [ ? 25 l`` and ``ESC [ ? 25 h`` set it too."""

    def clear(self):
        """Blank the screen, move the cursor to the top left and go back to plain text."""
        self._x = self._y = 0
        self._bold = self._inverse = False
        self._attr = NORMAL
        self._state = _TEXT
        self._erase()

    def _erase(self):
        for row in range(self.rows):
            self._cells[row][:] = self._blank_row
            self._dirty[row] = 1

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
                self._x = min((self._x // 8 + 1) * 8, self.cols - 1)
            elif c == 27:
                self._state = _ESC

    def _slot(self, c, attr):
        slot = self._sheet.slot(c, attr)
        if slot < 0:
            self._sheet.reclaim(self._cells + [self._cursor_cell])
            # Still full: 255 different characters are showing, so leave a gap.
            slot = max(self._sheet.slot(c, attr), 0)
        return slot

    def _put(self, c):
        if self._x >= self.cols:  # wrap is delayed until a character needs it
            self._newline()
        self._cells[self._y][self._x] = self._slot(c, self._attr)
        self._dirty[self._y] = 1
        self._x += 1

    def _newline(self):
        self._x = 0
        if self._y < self.rows - 1:
            self._y += 1
            return
        # Rotate the rows; drawing moves the pixels in one go.
        row = self._cells.pop(0)
        row[:] = self._blank_row
        self._cells.append(row)
        self._dirty.pop(0)
        self._dirty.append(1)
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
        cols, rows = self.cols, self.rows
        if self._private:
            if first == 25 and c in {104, 108}:  # ?25h shows the cursor, ?25l hides it
                self.cursor_visible = c == 104
            return
        step = max(first, 1)
        if c in {72, 102}:  # H, f
            self._y = min(max(first, 1), rows) - 1
            self._x = min(max(second, 1), cols) - 1
        elif c == 65:  # A
            self._y = max(self._y - step, 0)
        elif c == 66:  # B
            self._y = min(self._y + step, rows - 1)
        elif c == 67:  # C
            self._x = min(self._x + step, cols - 1)
        elif c == 68:  # D
            self._x = max(min(self._x, cols - 1) - step, 0)
        elif c == 74:  # J
            if first == 2:
                self._erase()
            elif first == 1:
                for row in range(self._y):
                    self._blank(row, 0, cols)
                self._blank(self._y, 0, min(self._x + 1, cols))
            else:
                self._blank(self._y, min(self._x, cols), cols)
                for row in range(self._y + 1, rows):
                    self._blank(row, 0, cols)
        elif c == 75:  # K
            if first == 1:
                self._blank(self._y, 0, min(self._x + 1, cols))
            elif first == 2:
                self._blank(self._y, 0, cols)
            else:
                self._blank(self._y, min(self._x, cols), cols)
        elif c == 109:  # m
            self._sgr(first)
            if self._parameter_count:
                self._sgr(second)

    def _blank(self, row, start, end):
        if start < end:
            self._cells[row][start:end] = self._blank_row[start:end]
            self._dirty[row] = 1

    def _sgr(self, n):
        if n == 0:
            self._bold = self._inverse = False
        elif n == 1:
            self._bold = True
        elif n == 7:
            self._inverse = True
        self._attr = INVERSE if self._inverse else BRIGHT if self._bold else NORMAL

    def _update_cursor(self, t):
        """Set the blink phase; the next flush draws it."""
        seen = self._y * (self.cols + 1) + self._x
        if seen != self._seen:  # stay solid while moving
            self._seen = seen
            self._blink_start = t
        self._cursor_on = int((t - self._blink_start) / BLINK) % 2 == 0

    def _place_cursor(self):
        """Mark the rows the cursor left and entered. Returns where to draw it, or -1, -1."""
        if self._cursor_on and self.cursor_visible:
            x, y = min(self._x, self.cols - 1), self._y
        else:
            x = y = -1
        if x != self._drawn_x or y != self._drawn_y:
            if self._drawn_y >= 0:
                self._dirty[self._drawn_y] = 1
            if y >= 0:
                self._dirty[y] = 1
            self._drawn_x, self._drawn_y = x, y
        return x, y

    def _cursor_slot(self, slot):
        """The slot that shows a character with the cursor on it."""
        c, attr = self._sheet.key(slot)
        slot = self._slot(c, NORMAL if attr == INVERSE else INVERSE)
        self._cursor_cell[0] = slot
        return slot
