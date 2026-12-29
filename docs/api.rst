API Reference
#############

The library has two screens to choose from. Both take the same text and escape
sequences, and both use the same screen looks (profiles).

* :class:`adafruit_crt.CRT` draws phosphor glow and persistence, scanlines,
  flicker, the glow line, static, and the power on, power off and degauss
  animations. It needs a board with PSRAM, such as the Fruit Jam or an ESP32-S3.
* :class:`adafruit_crt.text.TextCRT` draws the same text and colors with
  scanlines and the glow line, but no glow or fade. It runs on any RP2040,
  RP2350, ESP32-S2 or ESP32-S3 board with a display.

A minimal program:

.. code-block:: python

    import adafruit_crt

    screen = adafruit_crt.CRT(profile="DEC VT220")
    screen.write("Hello from 1983\r\n$ ")
    while True:
        screen.update()

Call ``update()`` as often as you can. Nothing reaches the display without it.

.. contents:: On this page
   :local:
   :depth: 1


CRT
===

.. autoclass:: adafruit_crt.CRT
   :members: write, clear, update, profile, switch_to, power_on, power_off,
             degauss, glitch, is_on, busy, terminal, display, group
   :member-order: bysource


TextCRT
=======

.. autoclass:: adafruit_crt.text.TextCRT
   :members: write, clear, update, profile, cursor_visible, display, group
   :inherited-members:
   :member-order: bysource


Terminal
========

:class:`~adafruit_crt.CRT` keeps its text in a :class:`Terminal`, available as
:attr:`adafruit_crt.CRT.terminal`. You rarely need it directly:
:meth:`adafruit_crt.CRT.write` writes to it for you. The escape sequences listed
here also work with :class:`~adafruit_crt.text.TextCRT`.

.. autoclass:: adafruit_crt.terminal.Terminal
   :members: write, clear, cursor_visible
   :inherited-members:
   :member-order: bysource


Setting up the display
======================

.. autofunction:: adafruit_crt.make_display


Profiles
========

A profile is a dict holding a screen look: the phosphor color, the color of
the unlit screen and bezel, and how strong each effect is. Pass a profile, or
the name of a built-in one, as ``profile=`` to either screen.

Built-in profiles
-----------------

Colors
^^^^^^^

Colors are 0xRRGGBB. Every built-in look has a black unlit screen, ``bg`` of
``0x000000``. ``frame`` is the bezel, drawn only when the ``glass`` effect is on.

.. list-table::
   :header-rows: 1
   :widths: 32 15 15 38

   * - Name
     - ``fg``
     - ``frame``
     - Character
   * - ``"PC VGA"``
     - ``0xC8CCD0``
     - ``0xB8B0A0``
     - An IBM PC's VGA monitor: light gray
   * - ``"DEC VT100"``
     - ``0xDCE6FF``
     - ``0x8C8C88``
     - P4 white, short persistence
   * - ``"DEC VT220"``
     - ``0xFFB000``
     - ``0x8C8474``
     - P3 amber (the default)
   * - ``"TeleVideo 925"``
     - ``0x48FF70``
     - ``0x9A9A90``
     - P31 green
   * - ``"Lear Siegler ADM-3A"``
     - ``0x41FF00``
     - ``0x9A9A90``
     - P1 green, long persistence: moving text leaves trails
   * - ``"Qume QVT-102"``
     - ``0xFFA000``
     - ``0x8C8474``
     - P3 amber
   * - ``"Wyse 50"``
     - ``0x5CFF7A``
     - ``0x70747C``
     - P31 green

Effect levels
^^^^^^^^^^^^^

Each level runs from 0.0 (off) to 1.0. See :func:`~adafruit_crt.profiles.make_profile`
for what each one does. None of the built-in looks uses ``noise``, ``hsync``
or ``curve``: they are flat-glass monitors in good working order.

.. list-table::
   :header-rows: 1
   :widths: 28 12 12 12 12 12 12

   * - Name
     - ``bloom``
     - ``burnin``
     - ``flicker``
     - ``glowline``
     - ``jitter``
     - ``scanlines``
   * - ``"PC VGA"``
     - 0.45
     - 0.20
     - 0.06
     - 0.15
     - 0.05
     - 0.40
   * - ``"DEC VT100"``
     - 0.45
     - 0.25
     - 0.10
     - 0.20
     - 0.08
     - 0.45
   * - ``"DEC VT220"``
     - 0.55
     - 0.40
     - 0.08
     - 0.20
     - 0.08
     - 0.50
   * - ``"TeleVideo 925"``
     - 0.45
     - 0.45
     - 0.08
     - 0.20
     - 0.06
     - 0.50
   * - ``"Lear Siegler ADM-3A"``
     - 0.50
     - 0.70
     - 0.12
     - 0.25
     - 0.10
     - 0.55
   * - ``"Qume QVT-102"``
     - 0.50
     - 0.40
     - 0.08
     - 0.20
     - 0.06
     - 0.50
   * - ``"Wyse 50"``
     - 0.45
     - 0.50
     - 0.08
     - 0.20
     - 0.06
     - 0.50

Names are matched without regard to case.

Making your own
---------------

.. code-block:: python

    from adafruit_crt.profiles import make_profile

    blue = make_profile("Blue", fg=0x6FA8FF, scanlines=0.5, glowline=0.2)
    screen = adafruit_crt.CRT(profile=blue)

.. autofunction:: adafruit_crt.profiles.make_profile

.. autofunction:: adafruit_crt.profiles.find_profile

.. autodata:: adafruit_crt.profiles.LEVELS

.. autodata:: adafruit_crt.profiles.PROFILES
   :no-value:

For convenience, :func:`~adafruit_crt.profiles.make_profile`,
:func:`~adafruit_crt.profiles.find_profile`, :data:`~adafruit_crt.profiles.LEVELS`
and :data:`~adafruit_crt.profiles.PROFILES` can also be imported straight from
``adafruit_crt``.


Modules
=======

.. automodule:: adafruit_crt

.. automodule:: adafruit_crt.text

.. automodule:: adafruit_crt.terminal

.. automodule:: adafruit_crt.profiles
