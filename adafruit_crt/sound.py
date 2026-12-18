# SPDX-FileCopyrightText: 2026 Mikey Sklar for Adafruit Industries
# SPDX-License-Identifier: MIT
"""
`adafruit_crt.sound`
================================================================================

Optional terminal sounds for the Adafruit Fruit Jam: key clicks, the bell,
mains hum and the relay thunk of the power switch, played through its TLV320
DAC with synthio.

Needs ``adafruit_tlv320``. On a board without the DAC, the library or the I2S
pins, every method quietly does nothing and :attr:`Sound.error` says why.
"""

import array
import math
import random
import time

RATE = 22050
MCLK = 15_000_000
DAC_DB = -20  # dB; the driver's own quiet default


class Sound:
    """Key clicks, bell, mains hum and relay thunk on the Fruit Jam's DAC.

    :param bool enabled: False makes every method do nothing, without touching the DAC.

    Setting up pulses ``board.PERIPH_RESET`` to wake the DAC. On the Fruit Jam
    that pin also resets the ESP32-C6, so make the Sound before starting WiFi.
    The pin is held high until :meth:`deinit`.

    With no DAC, no library or no I2S pins, every method does nothing.
    Call :meth:`deinit`, or use it in a ``with`` block, to free the pins.
    """

    def __init__(self, enabled=True):
        self._synth = None
        self._humming = False
        self._parts = []  # kept alive while playing; freed if setup fails
        self.error = None
        """Why sound is off, or None when it is playing."""
        if not enabled:
            return
        try:
            self._open()
        except Exception as error:
            self._fail(error)

    def _open(self):  # noqa: PLR0914
        # Imported here so a board without them still runs, silently.
        import adafruit_tlv320  # noqa: PLC0415
        import audiobusio  # noqa: PLC0415
        import audiomixer  # noqa: PLC0415
        import board  # noqa: PLC0415
        import digitalio  # noqa: PLC0415
        import pwmio  # noqa: PLC0415
        import synthio  # noqa: PLC0415

        try:
            # Shared with the ESP32-C6, so something else may own it already.
            reset = digitalio.DigitalInOut(board.PERIPH_RESET)
            self._parts.append(reset)
            reset.switch_to_output(False)
            time.sleep(0.1)
            reset.value = True
            time.sleep(0.05)
        except ValueError:
            pass

        mclk = pwmio.PWMOut(board.I2S_MCLK, frequency=MCLK, duty_cycle=2**15)
        self._parts.append(mclk)
        dac = adafruit_tlv320.TLV320DAC3100(board.I2C())
        dac.configure_clocks(sample_rate=RATE, bit_depth=16, mclk_freq=MCLK)
        dac.headphone_output = True
        dac.speaker_output = True
        dac.dac_volume = DAC_DB

        # I2S starts only after the DAC is set up.
        i2s = audiobusio.I2SOut(board.I2S_BCLK, board.I2S_WS, board.I2S_DIN)
        self._parts.append(i2s)
        # About 46 ms per half buffer, to ride out slow frames.
        mixer = audiomixer.Mixer(
            voice_count=1,
            buffer_size=4096,
            channel_count=1,
            bits_per_sample=16,
            samples_signed=True,
            sample_rate=RATE,
        )
        self._parts.append(mixer)
        synth = synthio.Synthesizer(sample_rate=RATE, channel_count=1)
        self._parts.append(synth)

        sine = array.array("h", [int(28000 * math.sin(i * math.pi / 64)) for i in range(128)])
        hum = array.array(
            "h",
            [
                int(
                    15000 * math.sin(i * math.pi / 64)
                    + 8000 * math.sin(i * math.pi / 32)
                    + 4000 * math.sin(i * math.pi / 16)
                )
                for i in range(128)
            ],
        )
        hiss = array.array("h", [random.randint(-28000, 28000) for _ in range(512)])

        def pluck(seconds):
            return synthio.Envelope(
                attack_time=0.001, decay_time=seconds, release_time=seconds, sustain_level=0
            )

        def note(hz, wave, amplitude, envelope):
            return synthio.Note(hz, waveform=wave, amplitude=amplitude, envelope=envelope)

        tick, knock = pluck(0.012), pluck(0.03)
        # Three slightly different keys; each is a tick over a small knock.
        self._clicks = tuple(
            (note(hz, hiss, 0.16, tick), note(hz * 7, sine, 0.12, knock)) for hz in (29, 34, 40)
        )
        self._bell = (note(988, sine, 0.22, pluck(0.5)), note(1976, sine, 0.06, pluck(0.25)))
        self._thunk = (note(62, sine, 0.6, pluck(0.22)), note(21, hiss, 0.14, pluck(0.05)))
        self._hum = note(
            60,
            hum,
            0.05,
            synthio.Envelope(attack_time=0.6, decay_time=0, release_time=0.4, sustain_level=1.0),
        )

        i2s.play(mixer)
        mixer.voice[0].play(synth)
        self._synth = synth

    def deinit(self):
        """Stop the sound and release the DAC clock, the I2S pins and the mixer."""
        self._synth = None
        while self._parts:
            try:
                self._parts.pop().deinit()
            except Exception:
                pass

    def __enter__(self):
        return self

    def __exit__(self, exception_type, exception_value, traceback):
        self.deinit()

    def _fail(self, error):
        self.deinit()
        self.error = error

    def _press(self, notes):
        # Callers check self._synth first: without it the notes were never made.
        try:
            self._synth.press(notes)
        except Exception as error:
            self._fail(error)

    def click(self):
        """Play one key press, picking one of three slightly different keys."""
        if self._synth:
            self._press(random.choice(self._clicks))

    def bell(self):
        """Ring the terminal bell."""
        if self._synth:
            self._press(self._bell)

    def thunk(self):
        """Play the relay thunk of the power switch or the degauss coil."""
        if self._synth:
            self._press(self._thunk)

    @property
    def hum(self):
        """True while the faint mains hum plays. Set it to start or stop the hum."""
        return self._humming

    @hum.setter
    def hum(self, value):
        if not self._synth:
            return
        self._humming = bool(value)
        if self._humming:
            self._press(self._hum)
        else:
            self._synth.release(self._hum)
