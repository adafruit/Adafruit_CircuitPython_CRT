# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Phosphor persistence and bloom, done with whole-bitmap C calls."""

import math

import bitmaptools
import displayio

_L8 = displayio.Colorspace.L8
_SCREEN = bitmaptools.BlendMode.Screen
_NORMAL = bitmaptools.BlendMode.Normal
_FADE_MIN = 0.16  # seconds to fade to about 2 %
_FADE_MAX = 1.6
_LOSS_MIN = 0.03  # smaller fades round badly in 8 bits, so save them up


_BEAM = 0.12  # how much each dot bleeds sideways; more is softer and blurrier
_HALO = 0.6  # halo strength against the profile's bloom


class Phosphor:
    def __init__(self, geometry, effects):
        self._effects = effects
        width, height = geometry.tw, geometry.th
        row_height = geometry.cell_h
        self._width, self._height = width, height
        self._row_height, self._rows = row_height, geometry.rows
        self.raw = displayio.Bitmap(width, height, 256)  # plain glyphs, drawn by Terminal
        self.text = displayio.Bitmap(width, height, 256)  # what the beam draws: glyphs with glow
        self.tube = displayio.Bitmap(width, height, 256)  # what the tube shows
        self.scanlines = 0.0  # 0..1, baked in by bake_row
        self.ruled = False  # True: value 1 marks dark lines on a coloured background
        self._owed = 0.0  # time not yet faded
        self.fresh = 0  # one bit per text row to stamp into tube
        self._glyph = displayio.Bitmap(width, row_height, 256)
        self._blur = displayio.Bitmap(width, row_height, 256)
        self._scratch = displayio.Bitmap(width, row_height, 256)
        self._rule = displayio.Bitmap(width, row_height, 256)
        for i in range(1, row_height, 2):
            bitmaptools.fill_region(self._rule, 0, i, width, i + 1, 1)
        # The halo is worked out at half size, where blurring is four times cheaper.
        self._strip = displayio.Bitmap(width, 3 * row_height, 256)
        self._fat = displayio.Bitmap(width, 3 * row_height, 256)
        self._half = displayio.Bitmap(width // 2, 3 * row_height // 2, 256)
        self._half_scratch = displayio.Bitmap(width // 2, 3 * row_height // 2, 256)

    @staticmethod
    def _smear(bitmap, scratch, dx, dy, amount=0.5):
        """Blend `amount` of the bitmap moved by dx, dy back into it."""
        scratch.fill(0)
        w, h = bitmap.width, bitmap.height
        bitmaptools.blit(
            scratch,
            bitmap,
            max(dx, 0),
            max(dy, 0),
            x1=max(-dx, 0),
            y1=max(-dy, 0),
            x2=w - max(dx, 0),
            y2=h - max(dy, 0),
        )
        bitmaptools.alphablend(bitmap, bitmap, scratch, _L8, 1.0, amount, blendmode=_NORMAL)

    def _halo(self, row):
        """Soft glow for a text row, including what spills from the rows beside it."""
        width, height = self._width, self._row_height
        strip, fat, half, half_scratch = self._strip, self._fat, self._half, self._half_scratch
        y = row * height
        top = max(0, y - height)
        bottom = min(self._height, y + 2 * height)
        strip.fill(0)
        bitmaptools.blit(
            strip,
            self.raw,
            0,
            top - (y - height),
            x1=0,
            y1=top,
            x2=width,
            y2=bottom,
        )
        # Thicken strokes to two pixels so halving the size cannot miss any.
        bitmaptools.blit(fat, strip, 0, 0)
        bitmaptools.blit(
            fat,
            strip,
            1,
            0,
            x1=0,
            y1=0,
            x2=width - 1,
            y2=3 * height,
            skip_source_index=0,
        )
        bitmaptools.blit(
            fat,
            strip,
            0,
            1,
            x1=0,
            y1=0,
            x2=width,
            y2=3 * height - 1,
            skip_source_index=0,
        )
        bitmaptools.rotozoom(half, fat, ox=0, oy=0, px=0, py=0, scale=0.5)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
            self._smear(half, half_scratch, dx, dy)
        # Spreading dims it; screen with itself roughly doubles it back.
        bitmaptools.alphablend(half, half, half, _L8, 1.0, 1.0, blendmode=_SCREEN)
        # Back to full size, middle third only, then soften the doubled pixels.
        blur = self._blur
        bitmaptools.rotozoom(blur, half, ox=0, oy=0, px=0, py=height // 2, scale=2.0)
        self._smear(blur, self._scratch, 1, 0)
        self._smear(blur, self._scratch, 0, 1)
        return blur

    def bake_row(self, row, bloom):
        """Build text row `row` from the plain glyphs in raw: glow, beam blur, scanlines."""
        width, height = self._width, self._row_height
        self.fresh |= 1 << row
        if not self._effects["bloom"]:
            bloom = 0
        lines = min(self.scanlines, 1.0) if self._effects["scanlines"] else 0
        y = row * height
        text, glyph, scratch = self.text, self._glyph, self._scratch
        bitmaptools.blit(glyph, self.raw, 0, 0, x1=0, y1=y, x2=width, y2=y + height)
        if bloom > 0:
            # The beam is round, not square: let each dot bleed into its neighbours.
            bitmaptools.blit(scratch, glyph, 0, 0)
            soft = self._fat  # spare, sized for three rows; only the top row is used here
            bitmaptools.blit(soft, glyph, 0, 0)
            bitmaptools.blit(scratch, glyph, 1, 0, x1=0, y1=0, x2=width - 1, y2=height)
            bitmaptools.alphablend(glyph, glyph, scratch, _L8, 1.0, _BEAM, blendmode=_NORMAL)
            bitmaptools.blit(scratch, soft, 0, 0, x1=1, y1=0, x2=width, y2=height)
            bitmaptools.alphablend(glyph, glyph, scratch, _L8, 1.0, _BEAM, blendmode=_NORMAL)
            halo = self._halo(row)
            self._scale(scratch, halo, min(bloom, 1.0) * _HALO)
            bitmaptools.alphablend(glyph, glyph, scratch, _L8, 1.0, 1.0, blendmode=_SCREEN)
        if lines > 0:
            # Faint: a 240-line picture cannot place the dark gap between real scan lines.
            self._scale(scratch, glyph, 1.0 - 0.25 * lines)
            for i in range(1, height, 2):
                bitmaptools.blit(glyph, scratch, 0, i, x1=0, y1=i, x2=width, y2=i + 1)
        bitmaptools.blit(text, glyph, 0, y)

    def scroll(self, rows):
        """Move the picture up by some text rows."""
        self.fresh = (1 << self._rows) - 1  # every row moved
        # Upward overlap is safe: blit copies top to bottom when y < y1.
        for bitmap in (self.raw, self.text):
            bitmaptools.blit(
                bitmap,
                bitmap,
                0,
                0,
                x1=0,
                y1=rows * self._row_height,
                x2=self._width,
                y2=self._height,
            )

    def rule_row(self, row):
        """Put dark lines behind a finished text row."""
        width, height = self._width, self._row_height
        if self.ruled:
            self.fresh |= 1 << row
            y = row * height
            scratch = self._scratch
            bitmaptools.blit(scratch, self._rule, 0, 0)
            bitmaptools.blit(
                scratch,
                self.text,
                0,
                0,
                x1=0,
                y1=y,
                x2=width,
                y2=y + height,
                skip_source_index=0,
            )
            bitmaptools.blit(self.text, scratch, 0, y)

    @staticmethod
    def _scale(dest, source, level):
        # Over black, a Normal blend is a plain multiply.
        dest.fill(0)
        bitmaptools.alphablend(dest, dest, source, _L8, 1.0, level, blendmode=_NORMAL)

    def step(self, dt, burnin):
        """Fade the old image toward the new one, then stamp the lit pixels at their own level."""
        width, height = self._width, self._row_height
        text = self.text
        tube = self.tube
        if not self._effects["burnin"]:
            bitmaptools.blit(tube, text, 0, 0)
            return
        fade = _FADE_MIN + (_FADE_MAX - _FADE_MIN) * min(max(burnin, 0.0), 1.0)
        self._owed += max(dt, 0.0)
        loss = 1.0 - math.exp(-4.0 * self._owed / fade)
        if loss >= _LOSS_MIN:
            self._owed = 0.0
            bitmaptools.alphablend(tube, tube, text, _L8, 1.0, loss, blendmode=_NORMAL)
        # Rows that did not change keep their level through the fade.
        fresh, self.fresh = self.fresh, 0
        for row in range(self._rows):
            if fresh & (1 << row):
                y = row * height
                bitmaptools.blit(
                    tube,
                    text,
                    0,
                    y,
                    x1=0,
                    y1=y,
                    x2=width,
                    y2=y + height,
                    skip_source_index=0,
                )

    def clear(self):
        self.raw.fill(0)
        self.text.fill(0)
        self.tube.fill(0)
