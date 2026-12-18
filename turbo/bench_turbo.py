# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Time the viper kernels against the bitmaptools calls they replace, on the board.

Copy crt_turbo.mpy (built with -march=armv7emsp) to CIRCUITPY/lib, then run this
as code.py or paste it at the REPL. Needs no display.
"""

import gc
import time

import bitmaptools
import crt_turbo
import displayio

L8 = displayio.Colorspace.L8
NORMAL = bitmaptools.BlendMode.Normal
W, H, ROW_H = 318, 240, 12


def stride_of(bitmap):
    return len(memoryview(bitmap)) // bitmap.height


def timed(label, fn, n):
    gc.collect()
    t0 = time.monotonic_ns()
    for _ in range(n):
        fn()
    ms = (time.monotonic_ns() - t0) / n / 1e6
    print(f"{label:34s} {ms:8.3f} ms")
    return ms


tube = displayio.Bitmap(W, H, 256)
text = displayio.Bitmap(W, H, 256)
for y in range(0, H, 3):
    for x in range(0, W, 5):
        text[x, y] = 192
stride = stride_of(text)
print("stride", stride, "bytes for", W, "pixels")


def old_step():
    bitmaptools.alphablend(tube, tube, text, L8, 1.0, 0.3, blendmode=NORMAL)
    for row in range(0, H // ROW_H, 4):  # a few fresh rows, as when text arrives
        y = row * ROW_H
        bitmaptools.blit(tube, text, 0, y, x1=0, y1=y, x2=W, y2=y + ROW_H, skip_source_index=0)


def new_step():
    crt_turbo.fade_stamp(tube, text, H // ROW_H, ROW_H, stride, 77, 0x11111)
    tube.dirty()


a = timed("fade + stamp, bitmaptools", old_step, 10)
b = timed("fade + stamp, viper", new_step, 10)
print(f"speedup {a / b:.2f}x")

half = displayio.Bitmap(159, 18, 256)
scratch = displayio.Bitmap(159, 18, 256)
hs = stride_of(half)


def old_smears():
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
        scratch.fill(0)
        bitmaptools.blit(
            scratch,
            half,
            max(dx, 0),
            max(dy, 0),
            x1=max(-dx, 0),
            y1=max(-dy, 0),
            x2=159 - max(dx, 0),
            y2=18 - max(dy, 0),
        )
        bitmaptools.alphablend(half, half, scratch, L8, 1.0, 0.5, blendmode=NORMAL)


def new_smears():
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
        crt_turbo.smear(half, scratch, 159, 18, hs, dx, dy)
    half.dirty()


a = timed("8 halo smears, bitmaptools", old_smears, 20)
b = timed("8 halo smears, viper", new_smears, 20)
print(f"speedup {a / b:.2f}x")
print("bench done")
