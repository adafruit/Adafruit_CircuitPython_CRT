Introduction
============


.. image:: https://readthedocs.org/projects/adafruit-circuitpython-crt/badge/?version=latest
    :target: https://docs.circuitpython.org/projects/crt/en/latest/
    :alt: Documentation Status


.. image:: https://raw.githubusercontent.com/adafruit/Adafruit_CircuitPython_Bundle/main/badges/adafruit_discord.svg
    :target: https://adafru.it/discord
    :alt: Discord


.. image:: https://github.com/adafruit/Adafruit_CircuitPython_CRT/workflows/Build%20CI/badge.svg
    :target: https://github.com/adafruit/Adafruit_CircuitPython_CRT/actions
    :alt: Build Status


.. image:: https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json
    :target: https://github.com/astral-sh/ruff
    :alt: Code Style: Ruff

A text terminal for CircuitPython that looks like an old CRT monitor. Write text
and escape sequences to it, and it draws them on a DVI, SPI or built-in display.

.. image:: https://github.com/user-attachments/assets/0e9db667-33d2-4357-9225-84369c98c4b8
    :alt: TextCRT on a Fruit Jam TouchDeck, switching through the seven monitor looks

``TextCRT`` on a Fruit Jam TouchDeck, with simulated taps.

* ``TextCRT``: fast text without picture buffers
* ``CRT``: phosphor glow, fading, flicker and power animations
* Both have scanlines and a moving glow line
* Seven monitors built in, from VT100 to ADM-3A
* Make your own monitor with ``make_profile``
* Any fixed-width bitmap font, grid or dot size
* 53x20 text on 320x240, 80x24 on 640x480
* ``TextCRT`` runs on RP2040, without PSRAM
* ``CRT`` needs PSRAM, about 230 KB at 320x240

.. image:: https://raw.githubusercontent.com/mikeysklar/fj-crt-fuzzy-feel/main/media/demo.gif
    :alt: Fruit Jam showing a 486 booting Linux, IRIX, rogue, Solaris and MS-DOS on a CRT look

``CRT`` on a Fruit Jam, over DVI.


Dependencies
=============
This library depends on:

* `Adafruit CircuitPython <https://github.com/adafruit/circuitpython>`_ 11 or later
* An RP2040, RP2350, ESP32-S2 or ESP32-S3 board with a display. ``CRT`` also needs PSRAM.

It needs ``displayio``, and ``bitmaptools`` for ``CRT``, so it does not run
under Blinka on a computer.

`Purchase a Fruit Jam from the Adafruit shop <https://www.adafruit.com/product/6200>`_

Please ensure all dependencies are available on the CircuitPython filesystem.
This is easily achieved by downloading
`the Adafruit library and driver bundle <https://circuitpython.org/libraries>`_
or individual libraries can be installed using
`circup <https://github.com/adafruit/circup>`_.

Installing to a Connected CircuitPython Device with Circup
==========================================================

Make sure that you have ``circup`` installed in your Python environment.
Install it with the following command if necessary:

.. code-block:: shell

    pip3 install circup

With ``circup`` installed and your CircuitPython device connected use the
following command to install:

.. code-block:: shell

    circup install adafruit_crt

Or the following command to update an existing version:

.. code-block:: shell

    circup update

Usage Example
=============

.. code-block:: python

    import adafruit_crt

    screen = adafruit_crt.CRT(profile="DEC VT220")
    screen.write("\x1b[1mREADY\x1b[0m\r\n$ ")
    while True:
        screen.update()

``CRT()`` starts DVI itself, so create it before anything else allocates
memory. Call ``update()`` as often as you can: text written with ``write()``
only reaches the screen there, a few rows a frame.

Fast text, without the picture buffers:

.. code-block:: python

    from adafruit_crt.text import TextCRT

    screen = TextCRT(profile="TeleVideo 925")

Without a display, both use DVI if the board has it, or else ``board.DISPLAY``. For
an external display, create it with ``auto_refresh=False`` and pass it in:
``TextCRT(display)``.

Size and font:

.. code-block:: python

    from adafruit_bitmap_font import bitmap_font

    # 80x24 on 640x480 DVI
    screen = TextCRT(adafruit_crt.make_display(640, 480), cols=80, rows=24)

    # Any fixed-width font, for other character sets or more text
    screen = TextCRT(display, font=bitmap_font.load_font("/6x10.pcf"))

    # Double-size dots
    screen = TextCRT(display, scale=2)

``examples/crt_1993`` is the full demo: a 486 booting Slackware Linux and
MS-DOS, and serial terminals running mail, vi, rogue, IRIX and Solaris.

Speed
=====

Turn effects off for more frames a second:

.. code-block:: python

    screen = adafruit_crt.CRT(effects={"bloom": False, "burnin": False})

The glow around text costs the most. Each changed row has its glow worked out
again, which is why a full screen of new text takes a few frames to appear.

Documentation
=============
API documentation for this library can be found on `Read the Docs <https://docs.circuitpython.org/projects/crt/en/latest/>`_.

For information on building library documentation, please check out
`this guide <https://learn.adafruit.com/creating-and-sharing-a-circuitpython-library/sharing-our-docs-on-readthedocs#sphinx-5-1>`_.

Contributing
============

Contributions are welcome! Please read our `Code of Conduct
<https://github.com/adafruit/Adafruit_CircuitPython_CRT/blob/HEAD/CODE_OF_CONDUCT.md>`_
before contributing to help this project stay welcoming.
