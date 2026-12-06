# Developer guide

## Layout

* `lib/core/analysis/image_processor.dart` — the pipeline (large; split with `part` files in the same folder
  tree: `segmentation/`, `geometry/`, `fitting/`, `calibration/`, `reporting/`). See HOW_IT_WORKS.md.
* `lib/cli/result_io.dart` — JSON/CSV conversion. `bin/contact_angle.dart` — arguments, resizing, batch loop.
* `gui/` — `engine_client.py` (subprocess + JSON), `camera.py` (command builders), `roi.py` (coordinates),
  `results.py` (text), `widgets.py` ([-]/[+] selectors and their choice lists), `preview.py` (in-window MJPEG preview), `filepicker.py` (touch picker + USB discovery), `export.py` (dialog-free CSV export), `capture_check.py` (photo check + shutter chooser), `app.py` (Tkinter only).

## Differences from the Flutter app's engine

| Flutter app | This package |
|---|---|
| calibration profile via `rootBundle` | file read: `ImageProcessor.calibrationProfilePath`, `$CONTACT_ANGLE_CALIBRATION`, then `assets/calibration/` near the executable / cwd |
| temp dir via `path_provider` | `ImageProcessor.outputDirectory` (set by `--out-dir`) |
| — | `ImageProcessor.logListener` hook (used by `--verbose`) |
| region box in cropped-image coordinates | region box is in **original** photo pixels; the engine shifts it by the dark-border crop offset |
| no image shrinking | CLI shrinks to `--max-width` (default 1600) with area averaging before analysis |

Everything else (segmentation, fits, calibration, uncertainty) is byte-for-byte the Flutter project's code.

## Tests

```bash
dart pub get
dart test                               # Dart: unit + validation (≈ 3 min on a PC, longer on a Pi)
python3 -m unittest discover -s tests   # Python: window logic
build/contact_angle selftest            # end-to-end, 5 images
```

Validation tests: 19 ImageJ drops, 12 PFOTES drops, ROI, back-lit robustness, silhouette ADSA, synthetic caps.
`TestPaths.root` is the working directory — run from the project root.

## Retraining the calibration

Needs ≥ 8 (raw app angle, ImageJ angle) pairs from your own rig.

1. Get **raw** angles: `build/contact_angle analyze photos/ --no-calibration --csv raw.csv`
   (column `angle_deg`).
2. Build `pairs.csv` with header `raw_deg,reference_deg` (one row per image; reference = ImageJ LB-ADSA value).
3. `python3 tool/train_calibration.py pairs.csv -o assets/calibration/angle_calibration_profile.json`

The loader rejects profiles whose residual exceeds 4.5° or whose corrections exceed their stated maximum.
Re-run all tests and the self-test afterwards.

## Adding a camera backend

Add a branch to `build_capture_command` / `available_backends` in `gui/camera.py` and a unit test in
`tests/test_gui_logic.py`.
