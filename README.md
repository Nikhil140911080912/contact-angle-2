# Contact Angle Analyzer — Raspberry Pi edition

Measures the **static water contact angle** of a sessile drop from a back-lit side-view
photo, automatically, in the way ImageJ's LB-ADSA plugin does — but with no clicking
of points. Built for the IIT Bombay MEMS contact-angle rig.

This package is the **same analysis engine** as the Flutter phone/desktop app, without
the Flutter app wrapper. It runs directly on a Raspberry Pi:

| Part | What it is | Language |
|---|---|---|
| **Engine** (`bin/`, `lib/`) | Image analysis: silhouette → baseline → four fits → calibrated ensemble angle with uncertainty. Command-line tool `contact_angle`. | Dart (no Flutter) |
| **Window** (`gui/`) | Desktop window sized for the 800×480 Pi screen: open images, live preview and capture from the Pi camera or a USB webcam, draw a region box, run, view results, export CSV. It only *calls* the engine. | Python 3 + Tkinter |

## Quick start (Raspberry Pi OS 64-bit)

```bash
unzip contact_angle_pi.zip && cd contact_angle_pi
bash scripts/install_pi.sh        # one time: apt packages, Dart SDK, compile, self-test
bash scripts/run_gui.sh           # open the window
```

Or without the window:

```bash
build/contact_angle analyze photo.jpg                 # human-readable result
build/contact_angle analyze photos/ --csv out.csv     # a whole folder → CSV
build/contact_angle selftest                          # 5 reference images
```

## What you need

* Raspberry Pi **3B+ or newer**, **64-bit** Raspberry Pi OS (Bookworm or Bullseye) with desktop.
  32-bit OS will not work (no Dart SDK for 32-bit ARM). The 3B+ has 1 GB RAM — see
  [docs/PERFORMANCE.md](docs/PERFORMANCE.md).
* Internet during installation only. Nothing is sent anywhere at run time.
* Optional: Pi Camera Module or a USB (UVC) webcam for capture.

## Documentation

| Read this | For |
|---|---|
| [docs/INSTALL.md](docs/INSTALL.md) | step-by-step installation, swap, manual install, uninstall |
| [docs/USAGE.md](docs/USAGE.md) | how to measure a drop, from photo to number |
| [docs/GUI_GUIDE.md](docs/GUI_GUIDE.md) | every button of the window |
| [docs/PARAMETERS.md](docs/PARAMETERS.md) | what each setting and message on the screen means |
| [docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md) | command-line options, JSON and CSV fields |
| [docs/CAPTURE_GUIDE.md](docs/CAPTURE_GUIDE.md) | how to photograph the drop so the angle is trustworthy |
| [docs/QUALITY_TESTING.md](docs/QUALITY_TESTING.md) | simulated-camera tests of capture quality, what was found, limits |
| [docs/PERFORMANCE.md](docs/PERFORMANCE.md) | speed and memory on a Pi 3B+ |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | problems and fixes |
| [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) | the algorithms and the ImageJ calibration |
| [docs/VALIDATION.md](docs/VALIDATION.md) | accuracy results and their limits |
| [docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md) | layout, tests, retraining the calibration |
| [docs/GLOSSARY.md](docs/GLOSSARY.md) | terms |

## Accuracy in one paragraph

On 19 back-lit superhydrophobic drops (≈160°) the engine agrees with ImageJ LB-ADSA to
a mean of **3.2°** (no bias); on 12 PFOTES drops (111–135°) to about **1.5°**. ImageJ itself
scatters about 2.4° on these drops, so ~3.6° RMS is close to the floor. The ImageJ-matching
angle correction was trained on one rig and surface type and does nothing below 144°. Details
and caveats: [docs/VALIDATION.md](docs/VALIDATION.md).

## Project layout

```
contact_angle_pi/
├── bin/contact_angle.dart      command-line tool
├── lib/core/analysis/          the engine (segmentation, geometry, fitting, calibration)
├── lib/cli/result_io.dart      JSON + 34-column CSV writers
├── gui/                        Tkinter window and its logic modules
├── assets/calibration/         ImageJ-matching angle calibration profile
├── scripts/                    install, build, run, launcher
├── data/selftest/              5 reference images with expected angles
├── data/validation/            19 ImageJ drops + 12 PFOTES drops
├── test/                       Dart tests (engine)      tests/  Python tests (window)
├── tool/train_calibration.py   retrain the calibration from new ImageJ pairs
└── docs/
```
