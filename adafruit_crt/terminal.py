# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""
`adafruit_crt.terminal`
================================================================================

The text terminal that draws glyphs into the phosphor bitmaps.
"""

import bitmaptools

from ._glyphs import GlyphSheet
from ._grid import Grid

NORMAL_LEVEL = 192
BRIGHT_LEVEL = 255
INVERSE_LEVEL = 216
_INKS = (
    ((NORMAL_LEVEL, 0),) * 2,
    ((BRIGHT_LEVEL, 0),) * 2,
    ((0, INVERSE_LEVEL),) * 2,
)
ROWS_PER_FLUSH = 6  # glow makes each row costly, so big changes take a few frames


class Terminal(Grid):
    """A character terminal. Get one from :attr:`adafruit_crt.CRT.terminal`.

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

    def __init__(self, phosphor, geometry, font):
        super().__init__(geometry.cols, geometry.rows, GlyphSheet(font, 256, _INKS))
        self._phosphor = phosphor
        self._next_row = 0
        self._bloom = 0.0
        self.clear()

    def _erase(self):
        super()._erase()
        # The bitmaps are blanked here, so a row needs drawing only for its dark lines.
        for row in range(self.rows):
            self._dirty[row] = int(self._phosphor.ruled)
        self._scrolls = 0
        self._drawn_x = self._drawn_y = -1
        self._phosphor.raw.fill(0)
        self._phosphor.text.fill(0)

    def _newline(self):
        scrolls = self._scrolls
        super()._newline()
        if self._scrolls != scrolls and not self._dirty[0]:
            self._dirty[0] = 2  # the row it glowed into has gone

    def _set_bloom(self, x):
        """Change the glow and redraw every row."""
        self._bloom = x
        for row in range(self.rows):
            self._dirty[row] = 2
        self._flush(self.rows)

    def _flush(self, limit=ROWS_PER_FLUSH):
        """Redraw up to ``limit`` changed rows; the rest follow on later calls."""
        rows = self.rows
        if self._scrolls:
            if self._scrolls < rows:
                self._phosphor.scroll(self._scrolls)
            self._scrolls = 0

        # The cursor is part of its row, so moving it redraws old and new rows
        # and the bloom is baked again from clean glyphs.
        x, y = self._place_cursor()

        # Carry on below the last row drawn, so no row waits forever.
        row = self._next_row
        for _ in range(rows):
            change = self._dirty[row]
            if change:
                self._dirty[row] = 0
                self._draw_row(row, x if row == y else -1)
                if change == 1 and self._bloom > 0:
                    # Glow reaches into the rows above and below.
                    for near in (row - 1, row + 1):
                        if 0 <= near < rows and not self._dirty[near]:
                            self._dirty[near] = 2
                limit -= 1
            row = (row + 1) % rows
            if not limit:
                break
        self._next_row = row

    def _draw_row(self, row, cursor):
        text = self._phosphor.raw
        sheet = self._sheet
        width, height = sheet.cell_w, sheet.cell_h
        top = row * height
        bitmaptools.fill_region(text, 0, top, self.cols * width, top + height, 0)
        cells = self._cells[row]
        for col in range(self.cols):
            slot = cells[col]
            if col == cursor:
                slot = self._cursor_slot(slot)
            if slot:
                first = slot * height
                bitmaptools.blit(
                    text,
                    sheet.bitmap,
                    col * width,
                    top,
                    x1=0,
                    y1=first,
                    x2=width,
                    y2=first + height,
                )
        self._phosphor.bake_row(row, self._bloom)  # blank rows still catch glow from beside them
        self._phosphor.rule_row(row)
