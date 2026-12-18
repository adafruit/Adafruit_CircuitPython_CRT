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

A text terminal that looks like an old CRT, drawn over DVI: phosphor glow and
persistence, scanlines, flicker, the glow line of the scanning beam, and the
power on, power off and degauss animations. Seven monitors are built in, from
a white DEC VT100 to a long-persistence green ADM-3A, and ``make_profile``
makes more.

.. image:: https://raw.githubusercontent.com/mikeysklar/fj-crt-fuzzy-feel/main/media/demo.gif
    :alt: Fruit Jam showing a 486 booting Linux, IRIX, rogue, Solaris and MS-DOS on a CRT look

The picture is 320x240 with 53 columns by 20 rows of text. It runs at 4 to 10
frames a second on the Fruit Jam, which is about right for text arriving at
serial line speeds.


Dependencies
=============
This library depends on:

* `Adafruit CircuitPython <https://github.com/adafruit/circuitpython>`_ 11 or later
* An RP2350 board with DVI out and PSRAM, such as the Adafruit Fruit Jam
* `Adafruit CircuitPython TLV320 <https://github.com/adafruit/Adafruit_CircuitPython_TLV320>`_,
  only for the optional ``adafruit_crt.sound`` key clicks and bell

It needs ``picodvi``, ``bitmaptools`` and ``displayio``, so it does not run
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
