# turbo: viper kernels for the CRT library (experimental)

Plain Python with `@micropython.viper`, compiled to machine code by
`mpy-cross -march=armv7emsp`. No C, no natmod. Not part of the `adafruit_crt` package:
the bundle's `mpy-cross` has no `-march` and cannot compile viper.

| Kernel | Replaces | Runs |
|---|---|---|
| `fade_stamp` | `bitmaptools.alphablend` over the whole picture plus a `blit` per fresh row, in `Phosphor.step` | every frame, 76 k pixels |
| `smear` | `fill` + `blit` + `alphablend` per blur step, in `Phosphor._halo` | 10 per changed row |

Why these: nearly all the frame time is in `bitmaptools`, which is already C,
so viper cannot speed up the Python around it. It can only win where one
viper pass does the work of several C passes, or does integer maths in place
of the float maths `alphablend` does per pixel.

## Status

- Correct on CPython against the `bitmaptools` maths: `python3 turbo/test_crt_turbo.py`.
- Compiles for `armv7emsp` with CircuitPython 11's `mpy-cross` (mpy v6.3).
- **Not yet timed on a board.** `bench_turbo.py` times both paths. The library
  keeps using `bitmaptools` until the numbers show a win.

## Try it

```sh
mpy-cross -march=armv7emsp -o crt_turbo.mpy turbo/crt_turbo.py
cp crt_turbo.mpy /Volumes/CIRCUITPY/lib/
cp turbo/bench_turbo.py /Volumes/CIRCUITPY/code.py
```

CircuitPython 11 loads native `.mpy` files on RP2 boards
(`CIRCUITPY_LOAD_NATIVE`), without the board having the native emitter.
