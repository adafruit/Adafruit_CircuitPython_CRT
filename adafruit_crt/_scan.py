# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Shows the phosphor bitmap as bands, with flicker, glow line and vignette."""

import math
import random

import displayio

from .profiles import ramp

# Brightness of each palette level. BASE is the normal picture.
GAINS = (0.70, 0.76, 0.82, 0.88, 0.94, 1.0, 1.03, 1.06, 1.09, 1.12)
# Part of the fg colour added to the background, so the glow line shows on black.
LIFTS = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.012, 0.025, 0.04, 0.055)
GAIN_LEVELS = len(GAINS)
BASE = 5

GLOW_PERIOD = 6.0  # seconds for the glow line to cross the tube
GLOW_HALF = 8  # bands on each side of its centre
FLICKER_STEP = 0.05  # seconds between flicker changes
CURVE_MAX = 4  # px


class Scan:
    def __init__(self, geometry, phosphor, effects):
        self._geo = geometry
        self._effects = effects
        self.group = displayio.Group(x=self._geo.tx, y=self._geo.ty)
        self._phosphor = phosphor
        self._palettes = [displayio.Palette(256) for _ in range(GAIN_LEVELS)]
        self._bands = []
        for i in range(self._geo.bands):
            band = displayio.TileGrid(
                phosphor.tube,
                pixel_shader=self._palettes[BASE],
                tile_width=self._geo.tw,
                tile_height=self._geo.band,
                default_tile=i,
                y=i * self._geo.band,
            )
            self._bands.append(band)
            self.group.append(band)
        self._level = [BASE] * self._geo.bands
        self._x = [0] * self._geo.bands
        self._curve = [0] * self._geo.bands
        # Static dimming toward the top and bottom edge.
        self._vignette = bytearray(self._geo.bands)
        for i in range(self._geo.bands):
            edge = min(i, self._geo.bands - 1 - i)
            self._vignette[i] = max(0, 4 - edge // 2) if self._effects["vignette"] else 0
        self._flicker = 0
        self._flicker_time = 0

    def set_profile(self, profile):  # noqa: PLR0914
        # Phosphor bakes the scanlines; call Terminal._set_bloom() after this.
        self._phosphor.scanlines = profile["scanlines"] if self._effects["scanlines"] else 0

        fg = profile["fg"]
        colors = ramp(fg, profile["bg"])
        fr, fgr, fb = fg >> 16, (fg >> 8) & 255, fg & 255
        for n in range(GAIN_LEVELS):
            pal = self._palettes[n]
            gain = int(GAINS[n] * 256)
            lift = int(LIFTS[n] * 256)
            r0, g0, b0 = fr * lift, fgr * lift, fb * lift
            for i in range(256):
                c = colors[i]
                r = ((c >> 16) * gain + r0) >> 8
                g = (((c >> 8) & 255) * gain + g0) >> 8
                b = ((c & 255) * gain + b0) >> 8
                r = min(r, 255)
                g = min(g, 255)
                b = min(b, 255)
                pal[i] = r << 16 | g << 8 | b

            # Equal 5-bit steps, or RGB565 rounding turns the background purple.
            pal[0] &= 0xF8F8F8
        # On a coloured background the scanlines show between the letters too.
        lines = self._phosphor.scanlines
        self._phosphor.ruled = bool(profile["bg"] and lines)
        if self._phosphor.ruled:
            for pal in self._palettes:
                c = pal[0]
                dark = 0
                for shift in (16, 8, 0):
                    dark |= int(((c >> shift) & 255) * (1 - 0.4 * lines)) << shift
                pal[1] = dark

        self.edge = self._palettes[BASE - 3][0]  # background near the rim

        # Rows near the top and bottom lean right, like the edge of a curved tube.
        depth = profile["curve"] * CURVE_MAX
        mid = max((self._geo.rows - 1) / 2, 0.5)
        for i in range(self._geo.bands):
            # One shift per text row, so letters are never sheared.
            d = (i * self._geo.band // self._geo.cell_h - mid) / mid
            self._curve[i] = int(depth * d * d + 0.5)

    def update(self, t, profile, offsets):
        if self._effects["flicker"]:
            if not 0 <= t - self._flicker_time < FLICKER_STEP:
                self._flicker_time = t
                self._flicker = -1 if random.random() < profile["flicker"] * 0.5 else 0
        else:
            self._flicker = 0

        count = self._geo.bands
        glow = profile["glowline"] if self._effects["glowline"] else 0
        # In 1/16 bands, integers to avoid allocation. Starts and ends off the tube.
        centre = int((t % GLOW_PERIOD) / GLOW_PERIOD * (count + 2 * GLOW_HALF) * 16)
        centre -= GLOW_HALF * 16
        peak = min(math.ceil(glow * 8), GAIN_LEVELS - 1 - BASE)

        flick = self._flicker
        pals = self._palettes
        levels = self._level
        xs = self._x
        curve = self._curve
        vignette = self._vignette
        bands = self._bands
        for i in range(count):
            level = BASE + flick - vignette[i]
            if peak:
                d = abs(i * 16 - centre)
                if d < GLOW_HALF * 16:
                    level += peak - peak * d // (GLOW_HALF * 16)
            if level != levels[i]:
                levels[i] = level
                bands[i].pixel_shader = pals[level]
            x = offsets[i] + curve[i]
            if x != xs[i]:
                xs[i] = x
                bands[i].x = x
