# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Viper kernels for adafruit_crt's per-pixel work. Experimental.

Compile for the board, never for the bundle:

    mpy-cross -march=armv7emsp -o crt_turbo.mpy crt_turbo.py    # RP2350

Each kernel works on a displayio.Bitmap through the buffer protocol, so the
caller passes the row stride (320 bytes for a 318 pixel L8 bitmap) and must
call bitmap.dirty() afterwards. Levels are 0..255 and every blend is integer
fixed point, so results differ from bitmaptools.alphablend by at most 1 level.
"""

import micropython


@micropython.viper
def fade_stamp(tube, text, rows: int, row_h: int, stride: int, strength: int, fresh: int):  # noqa: PLR0913, PLR0917
    """tube moves strength/256 of the way to text; rows flagged in `fresh` take text's lit pixels.

    One pass over the picture in place of bitmaptools.alphablend plus a blit per fresh row.
    """
    pixels = ptr8(tube)
    t = ptr8(text)
    i = 0
    for row in range(rows):
        stamp = (fresh >> row) & 1
        end = i + row_h * stride
        while i < end:
            a = pixels[i]
            b = t[i]
            if stamp and b:
                pixels[i] = b
            elif a != b:
                a += ((b - a) * strength) >> 8
                pixels[i] = a
            i += 1


@micropython.viper
def smear(bitmap, scratch, w: int, h: int, stride: int, dx: int, dy: int):  # noqa: PLR0913, PLR0917
    """bitmap = bitmap/2 + (bitmap moved by dx, dy)/2, the halo's blur step.

    scratch must be at least as large as bitmap. Replaces fill + blit + alphablend.
    """
    b = ptr8(bitmap)
    s = ptr8(scratch)
    n = h * stride
    i = 0
    while i < n:
        s[i] = b[i]
        i += 1
    # Columns that have a source pixel after the move; the rest blend with black.
    x0 = dx if dx > 0 else 0
    x1 = w + dx if dx < 0 else w
    for y in range(h):
        row = y * stride
        sy = y - dy
        if sy < 0 or sy >= h:
            for x in range(w):
                b[row + x] = s[row + x] >> 1
            continue
        src = sy * stride - dx
        for x in range(x0):
            b[row + x] = s[row + x] >> 1
        for x in range(x0, x1):
            b[row + x] = (s[row + x] + s[src + x]) >> 1
        for x in range(x1, w):
            b[row + x] = s[row + x] >> 1
