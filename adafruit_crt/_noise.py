# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Sparse static overlay and horizontal jitter for the CRT tube."""

import math
import random

import displayio

TILE = 64
SPECK_DENSITY = 0.035  # fraction of texture pixels lit


class Noise:
    def __init__(self, geometry):
        self._geo = geometry
        self._burst = 0.0
        self._forced = False
        self._phase = 0.0
        self.offsets = [0] * self._geo.bands

        self._texture = displayio.Bitmap(TILE, TILE, 4)
        for i in range(TILE * TILE):
            if random.random() < SPECK_DENSITY:
                self._texture[i] = 1 + random.randint(0, 2)

        self._palette = displayio.Palette(4)
        self._palette.make_transparent(0)
        self._palette[1] = 0x202020
        self._palette[2] = 0x404040
        self._palette[3] = 0x686868

        self.group = displayio.Group()
        self._grid = displayio.TileGrid(
            self._texture,
            pixel_shader=self._palette,
            width=(geometry.tw + TILE) // TILE + 1,  # one extra tile each way hides shift edges
            height=(geometry.th + TILE) // TILE + 1,
            tile_width=TILE,
            tile_height=TILE,
            x=self._geo.tx,
            y=self._geo.ty,
        )
        self.group.append(self._grid)

    def set_profile(self, profile):
        # Scale speck brightness by the profile's noise level.
        fg = profile["fg"]
        bg = profile["bg"]
        strength = 0.4 + 0.6 * profile["noise"]
        for idx, base in ((1, 0.25), (2, 0.45), (3, 0.7)):
            color = 0
            for shift in (16, 8, 0):
                low = (bg >> shift) & 0xFF
                high = (fg >> shift) & 0xFF
                color |= int(low + (high - low) * base * strength) << shift
            self._palette[idx] = color

    def burst(self, seconds):
        """Lose sync now, at full strength whatever the profile."""
        self._forced = True
        self._burst = max(self._burst, seconds)

    def update(self, t, dt, profile):
        offsets = self.offsets

        # Occasional bursts of sync loss, rarer when hsync is low.
        if self._burst <= 0.0 and random.random() < dt * 0.05 * profile["hsync"]:
            self._burst = 0.3 + 0.4 * random.random()
        if self._burst > 0.0:
            self._burst -= dt
        self._phase += dt * 9.0

        amplitude = 0.0
        if self._burst > 0.0:
            amplitude = 3.5 * (1.0 if self._forced else profile["hsync"])
        else:
            self._forced = False

        # Mostly 0; rare +/-1 jitter per text row, scaled by profile.
        jitter_chance = 0.03 * profile["jitter"]
        shift = 0
        for i in range(self._geo.bands):
            if i % (self._geo.cell_h // self._geo.band) == 0:
                shift = 0
                if random.random() < jitter_chance:
                    shift = 1 if random.random() < 0.5 else -1
            v = shift
            if amplitude:
                v += round(amplitude * math.sin(i * 0.35 + self._phase))
            offsets[i] = v

        if not self.group.hidden:
            # Static drifts to a new random position each update.
            # Shift only up/left so the grid always covers the tube's right/bottom edge.
            self._grid.x = self._geo.tx - random.randint(0, TILE - 1)
            self._grid.y = self._geo.ty - random.randint(0, TILE - 1)

        return offsets
