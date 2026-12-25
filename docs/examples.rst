Simple test
------------

Type on a USB keyboard or the serial console and watch it glow.

.. literalinclude:: ../examples/crt_simpletest.py
    :caption: examples/crt_simpletest.py
    :linenos:

Fast text
---------

``TextCRT``, the terminal without glow, on DVI or the built-in display. Type on
the serial console.

.. literalinclude:: ../examples/crt_text_simpletest.py
    :caption: examples/crt_text_simpletest.py
    :linenos:

80x24 on DVI
------------

80 columns by 24 rows on 640x480 DVI.

.. literalinclude:: ../examples/crt_text_80x24_dvi.py
    :caption: examples/crt_text_80x24_dvi.py
    :linenos:

SPI display
-----------

``TextCRT`` on an external ILI9341. Change the pins to match your wiring. It also
needs ``adafruit_ili9341``.

.. literalinclude:: ../examples/crt_text_spi.py
    :caption: examples/crt_text_spi.py
    :linenos:

Fruit Jam TouchDeck
-------------------

``TextCRT`` on the TouchDeck screen. Tap it for the next monitor. It also needs
``adafruit_ili9341`` and ``adafruit_tsc2007``.

.. literalinclude:: ../examples/crt_text_touchdeck.py
    :caption: examples/crt_text_touchdeck.py
    :linenos:

Profiles
--------

Switches through the built-in monitors and one made with ``make_profile``.

.. literalinclude:: ../examples/crt_profiles.py
    :caption: examples/crt_profiles.py
    :linenos:

Clock
-----

A big clock drawn with inverse-video blocks and cursor moves.

.. literalinclude:: ../examples/crt_clock.py
    :caption: examples/crt_clock.py
    :linenos:

Logger
------

Readings scroll up the screen; the ADM-3A's long persistence leaves trails.

.. literalinclude:: ../examples/crt_logger.py
    :caption: examples/crt_logger.py
    :linenos:

Modem
-----

A bulletin board's welcome arriving at 300 baud.

.. literalinclude:: ../examples/crt_modem.py
    :caption: examples/crt_modem.py
    :linenos:

Menu
----

An inverse-video menu bar moved with the arrow keys.

.. literalinclude:: ../examples/crt_menu.py
    :caption: examples/crt_menu.py
    :linenos:

1993
----

A PC and six serial terminals around a Slackware box: LILO, a Linux 0.99pl13
boot, MS-DOS 6.00, mail, vi, rogue, IRIX and Solaris. Copy both
files to ``CIRCUITPY``.

.. literalinclude:: ../examples/crt_1993/code.py
    :caption: examples/crt_1993/code.py
    :linenos:

.. literalinclude:: ../examples/crt_1993/sessions.py
    :caption: examples/crt_1993/sessions.py
    :linenos:
