# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""The default effect switches, and the screen geometry worked out from display and font."""

# The grid on a 320x240 screen with the built-in 6x12 font.
COLS, ROWS = 53, 20

# Copied by each CRT, which takes changes through its effects argument.
EFFECTS = {
    "bloom": True,
    "burnin": True,
    "scanlines": True,
    "flicker": True,
    "glowline": True,
    "noise": False,  # static specks
    "jitter": True,
    "hsync": True,
    "glass": False,  # drawn bezel and glare
    "vignette": False,  # darker top and bottom rows
}


class Geometry:
    """Sizes in pixels, before ``scale`` enlarges the picture.

    w, h: the screen. cell_w, cell_h: one character. cols, rows: the text grid.
    tw, th, tx, ty: the text area and its top left corner.
    band, bands: the strips that flicker and the glow line work on.
    """

    def __init__(self, display, font, cols, rows, scale):  # noqa: PLR0913, PLR0917
        self.scale = scale
        self.w = display.width // scale
        self.h = display.height // scale
        self.cell_w, self.cell_h = font.get_bounding_box()[:2]
        self.cols = cols or self.w // self.cell_w
        self.rows = rows or self.h // self.cell_h
        self.tw = self.cols * self.cell_w
        self.th = self.rows * self.cell_h
        if not 0 < self.tw <= self.w or not 0 < self.th <= self.h:
            raise ValueError(
                f"{self.cols}x{self.rows} text needs {self.tw}x{self.th} pixels, "
                + f"the screen has {self.w}x{self.h}"
            )
        self.tx = (self.w - self.tw) // 2
        self.ty = (self.h - self.th) // 2
        # At least 4 pixels high, and a whole number of bands to a text row.
        self.band = 4
        while self.cell_h % self.band and self.band < self.cell_h:
            self.band += 1
        self.bands = self.th // self.band
