# Capture-quality testing (simulation)

The real camera cannot be exercised away from the instrument, so the capture chain was tested against a **simulated
OV5647**. This document says what was simulated, what was found and what the limits are.

## What is simulated
`tests/simulation/` contains:

| File | Purpose |
|---|---|
| `gen_degradations.py` | Takes sharp photos and makes 13 degraded versions of each: defocus blur (σ 1.5, 3, 5, 8, 12 px at 1600 px width), saturated back-light with bloom (×1.5, ×2.5, ×4), under-exposure (×0.25, ×0.12) and sensor noise (σ 12, 25). |
| `rpicam-still` | A stand-in for the camera program: brightness proportional to shutter × gain, clipping at 255 with bloom around clipped areas, noise, optional defocus. |
| `run_tune_e2e.py` | Starts the real window, presses **Tune** with the stand-in camera on the PATH and captures the tuned photo. Needs a display (`xvfb-run -a -s "-screen 0 800x480x24" python3 run_tune_e2e.py scene.jpg 0 4000 out_dir`). |

## Results (6 sharp photos from the supplied set, engine at Max size 1600)
Error = engine angle on the degraded picture minus the angle on the sharp original.

| Condition | Result |
|---|---|
| Blur σ ≤ 3 px | error ≤ 4° (one drop up to 4°) |
| Blur σ = 5–8 px | error up to 9° |
| Blur σ = 12 px | error 3–14°; the capture check flags it as *blurry* |
| Saturated back-light (bloom) | error 6° to 147° or no result. **Before 1.4.3 the capture check did not flag this**; it now reports *saturated* (hard failure) whenever more than 5 % of the picture is pure white (good photos have ≈ 0 %) |
| Under-exposed | engine fails; flagged *dark / no contrast* |
| Noise σ ≤ 25 | error ≤ 3.5° (one large drop 16°, see below) |

Of 78 simulated captures, every case with an error above 16° or no result was flagged by the check; 4 of 78 had 5–16°
errors without a check flag (moderate blur 5–8 px on three drops and noise on one large drop,
which the engine itself marks `low_precision_outline`).

**End to end (Tune → capture → analyse):** 36 simulated conditions (6 drops × 3 scene brightnesses × sharp/blurred).
Tune chose a non-saturating shutter every time (1000 / 4000 / 8000 µs for scenes needing 1.5 / 4 / 9 ms), the check
passed all 36, the engine returned a result for all 36, mean absolute error 2.6°, median 1.2°, worst 11.8° (the large
drop whose standard segmentation fails after resampling; the engine's fallback outline was used and flagged).

## What was changed because of these tests
* The capture check now fails a saturated back-light (it used to pass it).
* **Tune** penalises any clipping, starts at 300 µs and stops climbing the ladder once the picture clips.
* The engine gained a fallback that builds the drop outline from the dark drop body when the standard segmentation
  fails (1.jpg: 83° → 147°; a perturbed large drop: 83° → 141–153°). Its results carry a `low_precision_outline`
  caution because the outline is a simple threshold edge.
* ImageJ validation after all changes: 19 drops mean absolute error 3.20°; 12 reference drops 1.56° (unchanged).

## Limits
* The simulation reproduces exposure, bloom, defocus and noise; it does **not** reproduce the real lens (colour fringes,
  vignetting), the real auto-exposure, or your lighting geometry. Treat it as a regression test of the software, not as a
  guarantee for the hardware: the photo of the live screen still has to be judged by the **Check** button on the Pi.
* No ImageJ reference exists for the 75 supplied photos, so "error" above is relative to the sharp original, not to truth.
