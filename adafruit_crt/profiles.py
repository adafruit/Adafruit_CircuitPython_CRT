# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""
`adafruit_crt.profiles`
================================================================================

Screen looks: phosphor colour and effect strengths from 0.0 to 1.0.
"""

LEVELS = (
    "bloom",
    "burnin",
    "flicker",
    "glowline",
    "noise",
    "jitter",
    "hsync",
    "curve",
    "scanlines",
)
"""Effect strengths a profile holds, each 0.0 to 1.0."""


def make_profile(name, fg, bg=0x000000, frame=0x8C8474, **levels):
    """Make a screen look.

    :param str name: shown by examples and used by :func:`find_profile` to find it
    :param int fg: phosphor colour as 0xRRGGBB, what full brightness looks like
    :param int bg: colour of an unlit screen
    :param int frame: bezel colour, only drawn when the ``glass`` effect is on
    :param float levels: any of :data:`LEVELS` from 0.0 to 1.0; the rest are 0

    ``bloom`` is the glow around text, ``burnin`` how long the phosphor holds an
    image (0 is short, 1 is P1-green long), ``flicker`` the brightness wobble,
    ``glowline`` the bright line the beam leaves as it scans down, ``noise`` the
    static specks, ``jitter`` the sideways line wobble, ``hsync`` how far a sync
    fault tears the picture, ``curve`` the bulge of curved glass and ``scanlines``
    how dark the gaps between lines are.
    """
    profile = {"name": name, "fg": fg, "bg": bg, "frame": frame}
    for key in LEVELS:
        profile[key] = 0.0
    for key, value in levels.items():
        if key not in profile:
            raise ValueError("unknown level: " + key)
        profile[key] = value
    return profile


def _profile(name, colors, levels):
    fg, bg, frame = colors
    return make_profile(name, fg, bg, frame, **dict(zip(LEVELS, levels)))


# Flat glass, no static, no sync faults: only what a working tube does.
# Levels: bloom burnin flicker glowline noise jitter hsync curve scanlines
PROFILES = (
    # An IBM PC's VGA monitor.
    _profile(
        "PC VGA", (0xC8CCD0, 0x000000, 0xB8B0A0), (0.45, 0.2, 0.06, 0.15, 0.0, 0.05, 0.0, 0.0, 0.4)
    ),
    # P4 white, short persistence.
    _profile(
        "DEC VT100",
        (0xDCE6FF, 0x000000, 0x8C8C88),
        (0.45, 0.25, 0.1, 0.2, 0.0, 0.08, 0.0, 0.0, 0.45),
    ),
    # P3 amber.
    _profile(
        "DEC VT220",
        (0xFFB000, 0x000000, 0x8C8474),
        (0.55, 0.4, 0.08, 0.2, 0.0, 0.08, 0.0, 0.0, 0.5),
    ),
    # P31 green.
    _profile(
        "TeleVideo 925",
        (0x48FF70, 0x000000, 0x9A9A90),
        (0.45, 0.45, 0.08, 0.2, 0.0, 0.06, 0.0, 0.0, 0.5),
    ),
    # P1 green, long persistence: moving things leave trails.
    _profile(
        "Lear Siegler ADM-3A",
        (0x41FF00, 0x000000, 0x9A9A90),
        (0.5, 0.7, 0.12, 0.25, 0.0, 0.1, 0.0, 0.0, 0.55),
    ),
    # P3 amber.
    _profile(
        "Qume QVT-102",
        (0xFFA000, 0x000000, 0x8C8474),
        (0.5, 0.4, 0.08, 0.2, 0.0, 0.06, 0.0, 0.0, 0.5),
    ),
    # P31 green.
    _profile(
        "Wyse 50", (0x5CFF7A, 0x000000, 0x70747C), (0.45, 0.5, 0.08, 0.2, 0.0, 0.06, 0.0, 0.0, 0.5)
    ),
)
"""The built-in screen looks, as dicts made by :func:`make_profile`."""


def find_profile(name):
    """Return the built-in profile called ``name``, matched without case."""
    want = name.lower()
    for profile in PROFILES:
        if profile["name"].lower() == want:
            return profile
    raise ValueError("no profile named " + name)


def ramp(fg, bg, n=256):
    """Return n colours from bg up to fg, easing toward white in the top 15%."""
    knee = 0.85
    out = []
    for i in range(n):
        f = i / (n - 1)
        if f <= knee:
            a, b, mix = bg, fg, f / knee
        else:
            a, b, mix = fg, 0xFFFFFF, (f - knee) / (1 - knee) * 0.4
        color = 0
        for shift in (16, 8, 0):
            low = (a >> shift) & 255
            color |= int(low + (((b >> shift) & 255) - low) * mix) << shift
        out.append(color)
    return tuple(out)
