# Speed and memory

## What was measured (x86-64 Linux sandbox, native build, 1600-px images)

| Max width | Time per image | Angle shift vs 1600 (2 test drops) |
|---|---|---|
| 1600 (default) | ≈ 3.8 s | — |
| 1000 | ≈ 2.5 s | +1.0°, +1.3° |
| 800 | ≈ 2.9 s | +3.5°, −1.5° |

Peak memory ≈ 320–370 MB for a 1600-px image (native build). A JIT run (`dart run`) peaked at ≈ 615 MB.
The 19-image set takes about 70 s there.

## Measured on a real Pi 3B+

A 1920×1080 photo analysed at *Max size* 1600 took **27.3 s** (reported by the window on the user's Pi 3B+; that run found no
angle because the surface was not in the picture, so a successful run may differ somewhat).

## What to expect on a Pi 3B+ (estimate for other cases)

The Cortex-A53 is several times slower per core than a desktop CPU, so plan on **roughly 15–40 s per
1600-px image**, and about 0.4 GB of RAM for the engine plus the window (~100 MB) plus the desktop. It
fits in 1 GB, but leave other programs closed and keep swap enabled. A Pi 4 or 5 is 2–5× faster.
Run `time build/contact_angle selftest` once after installing to get your own figure.

## Tips

* Use the compiled `build/contact_angle`, not `dart run` (start-up ≈ 20× faster, half the memory).
* Capture at 1920×1080 (about 2 MP) — plenty for a drop that fills half the frame. Very large
  captures (12 MP) are shrunk to the max width anyway; they only cost transfer time.
* Do not go below 1000 px unless speed matters more than ±1° of accuracy.
* Batches run one image at a time on purpose (memory).
* Leave the live preview off while analysing (it is stopped automatically); it competes for CPU.

## Accuracy vs resolution

Angle sensitivity grows with drop size in pixels: error ≈ 1/(R·sinθ) per pixel of edge/baseline error. A
bigger drop in the frame beats a bigger sensor. Shrinking the picture shrinks R and the baseline
precision, which is why the result moves slightly when `--max-width` is lowered.

## Live preview cost

The in-window preview streams 640-px-wide MJPEG at about 8 frames/s (software-encoded on a 3B+, roughly one
CPU core). It is stopped automatically before **Capture** and before **ANALYSE**. Leave it off when not framing.
