# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""Check the viper kernels on CPython against the bitmaptools maths they replace.

Run: python3 turbo/test_crt_turbo.py
"""

import builtins
import random
import sys
import types

# Stand-ins so the viper source runs as plain Python.
sys.modules["micropython"] = types.SimpleNamespace(viper=lambda f: f)
builtins.ptr8 = lambda buf: buf

import crt_turbo  # noqa: E402

W, H, STRIDE, ROW_H = 318, 24, 320, 12


def blend(dst, src, level):
    """bitmaptools.alphablend Normal on L8 with alpha 1 and `level`: level*src + (1-level)*dst."""
    return [int(level * s + (1 - level) * d) for d, s in zip(dst, src)]


def check_fade_stamp():
    rng = random.Random(1)
    tube = bytearray(rng.randrange(256) for _ in range(STRIDE * H))
    text = bytearray(rng.choice((0, 0, 0, 192, 255)) for _ in range(STRIDE * H))
    strength = 77  # about 0.3
    fresh = 0b10  # second text row
    want = bytearray(tube)
    want[:] = bytes(blend(tube, text, strength / 256))
    for i in range(ROW_H * STRIDE, 2 * ROW_H * STRIDE):
        if text[i]:
            want[i] = text[i]
    got = bytearray(tube)
    crt_turbo.fade_stamp(got, text, H // ROW_H, ROW_H, STRIDE, strength, fresh)
    worst = max(abs(a - b) for a, b in zip(got, want))
    assert worst <= 1, worst
    return worst


def check_smear():
    rng = random.Random(2)
    w, h, stride = 159, 18, 160
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2)):
        img = bytearray(rng.randrange(256) for _ in range(stride * h))
        moved = bytearray(stride * h)  # scratch after fill(0) and the offset blit
        for y in range(h):
            for x in range(w):
                sx, sy = x - dx, y - dy
                if 0 <= sx < w and 0 <= sy < h:
                    moved[y * stride + x] = img[sy * stride + sx]
        want = bytearray(img)
        for y in range(h):
            for x in range(w):
                i = y * stride + x
                want[i] = int(0.5 * moved[i] + 0.5 * img[i])
        got = bytearray(img)
        crt_turbo.smear(got, bytearray(stride * h), w, h, stride, dx, dy)
        rows = [i for i in range(stride * h) if i % stride < w]
        worst = max(abs(got[i] - want[i]) for i in rows)
        assert worst <= 1, (dx, dy, worst)
    return worst


print("fade_stamp worst difference", check_fade_stamp())
print("smear worst difference", check_smear())
print("ok")
