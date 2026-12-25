# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Glyphs drawn from the font on first use, into one bitmap of character cells."""

import displayio

NORMAL, BRIGHT, INVERSE = 0, 1, 2
# displayio draws tile numbers as 8 bits, so a bitmap can hold no more tiles than this.
SLOTS = 255


class GlyphSheet:
    """Draws characters into numbered cells ("slots") of a bitmap.

    :param font: a fixed-width font: ``terminalio.FONT`` or one from ``adafruit_bitmap_font``
    :param int depth: values per pixel of the bitmap
    :param inks: for each attribute, (ink, paper) for even pixel rows and for odd ones

    Slot 0 is always the plain space.
    """

    def __init__(self, font, depth, inks):
        self._font = font
        self._inks = inks
        box = font.get_bounding_box()
        self.cell_w, self.cell_h = box[:2]
        self._left, self._descent = box[2:] if len(box) > 2 else (0, 0)
        # One glyph above the other keeps each one's pixels together, which PSRAM reads faster.
        self.bitmap = displayio.Bitmap(self.cell_w, SLOTS * self.cell_h, depth)
        self._slots = {32: 0}  # character and attribute -> slot
        self._keys = [32]  # slot -> character and attribute
        self._free = []
        self._draw(0, 32, NORMAL)

    def slot(self, code, attr):
        """The slot showing a character, or -1 when every slot is taken."""
        key = attr << 24 | code
        slot = self._slots.get(key)
        if slot is None:
            if self._free:
                slot = self._free.pop()
                self._keys[slot] = key
            elif len(self._keys) < SLOTS:
                slot = len(self._keys)
                self._keys.append(key)
            else:
                return -1
            self._slots[key] = slot
            self._draw(slot, code, attr)
        return slot

    def key(self, slot):
        """The (character, attribute) in a slot."""
        key = self._keys[slot]
        return key & 0xFFFFFF, key >> 24

    def reclaim(self, rows):
        """Free every slot that no row of the screen uses."""
        used = bytearray(SLOTS)
        used[0] = 1
        for row in rows:
            for slot in row:
                used[slot] = 1
        self._free = [slot for slot in range(SLOTS) if not used[slot]]
        for slot in self._free:
            self._slots.pop(self._keys[slot], None)

    def _draw(self, slot, code, attr):
        width, height, bitmap = self.cell_w, self.cell_h, self.bitmap
        first = slot * height
        even, odd = self._inks[attr]
        for y in range(height):
            paper = (odd if y & 1 else even)[1]
            for x in range(width):
                bitmap[x, first + y] = paper
        if code == 32:
            return
        glyph = self._font.get_glyph(code) or self._font.get_glyph(63)
        if glyph is None:
            return
        source = glyph.bitmap
        across = source.width // glyph.width
        source_x = glyph.tile_index % across * glyph.width
        source_y = glyph.tile_index // across * glyph.height
        # The bounding box's y offset is how far the font reaches below the baseline.
        top = height + self._descent - glyph.height - glyph.dy
        indent = glyph.dx - self._left
        for y in range(max(0, -top), min(glyph.height, height - top)):
            ink = (odd if (top + y) & 1 else even)[0]
            for x in range(max(0, -indent), min(glyph.width, width - indent)):
                if source[source_x + x, source_y + y]:
                    bitmap[indent + x, first + top + y] = ink
