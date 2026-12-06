# Changelog

## 1.4.3 — tested against a simulated camera
* **Check** now reports a saturated back-light as a hard failure (it previously passed it, although simulated
  saturated captures gave errors up to 147°) and suggests a much shorter shutter.
* Engine: outline fallback from the dark drop body when the standard segmentation fails; `low_precision_outline`
  caution when used. All 75 supplied photos now give a result (127°–154°, median 147°).
* Tune stops as soon as the picture clips. New `docs/QUALITY_TESTING.md` and `tests/simulation/` (stand-in camera,
  degradation generator, end-to-end Tune test).

## 1.4.2 — focus assist and a better Tune
* **Focus assist:** the live status line shows `focus N (best M)`; turn the lens ring until N reaches M.
* **Tune** now penalises any saturated back-light (it used to accept a white-out window that hid the drop edge) and
  tries shutters from 300 µs.
* New step-by-step section in `docs/CAPTURE_GUIDE.md` for getting a sharp silhouette with the Rev 1.3 camera.

## 1.4.1 — zoom and exposure help
* **Zoom / pan** page in *Camera sliders* (button *Zoom / pan ▸*): Zoom 1–8×, Pan X, Pan Y. It uses a window on the
  full-resolution sensor (`--roi` with `--mode 2592:1944`), so the drop gets real extra pixels; the saved photo is
  sized to the real pixels in the window (e.g. 3× → 864×648) and is not a cropped copy of a larger picture.
  The live preview shows the same window.
* Live status now says **TOO BRIGHT** / **too dark** with what to do.
* Slider panel: value labels no longer sit against the neighbouring slider's name.

## 1.4.0 — Pi Camera Rev 1.3 sliders and a drop-detection fix
* **Camera sliders** (button *Camera sliders* in the left column): Shutter (Auto, 200–66000 µs, log scale), Gain
  1–16, Brightness, Contrast, Sharpness and Exposure compensation. Values are saved and restored at the next start.
  While Live preview runs, releasing a slider restarts the preview with the new values (about 1 s).
* Resolution list now matches the 5 MP OV5647 sensor of the Camera Module Rev 1.3: 640×480, 1296×972, 1280×720,
  1920×1080, 2592×1944. Default is 2592×1944 (full sensor, most pixels on the drop).
* **Engine fix (drops with a bright internal reflection on a light/textured surface):** the baseline was sometimes put
  on the drop's widest line, so a ~150° drop read ~88° (or 5°, or "no droplet"). The engine now (a) finds the compact
  dark drop body and uses its bottom as the baseline when the normal detectors disagree with it, and (b) detects a
  silhouette that covers only the upper cap. When the correction cannot be applied, the result carries a
  `baseline_suspect` caution.
* Validation unchanged: 19 ImageJ drops mean abs. error 3.20°, 12 reference drops 1.56°.

## 1.3.0 — capture setup help
* **Check** button and automatic check after every capture / failed analysis: explains in plain words why a photo
  will not work (surface not visible, blur, contrast, drop cut or too small).
* **Tune** button (Pi camera): tries a ladder of shutter times with fixed gain, picks the best, sets Shutter, captures
  and checks a full-size photo.
* Live preview status line now shows brightness, focus (good/soft/blurry) and whether the surface is visible.
* When a shutter is fixed the gain is fixed at 1.0 for repeatable brightness.
* Engine-measured surface tilt above 2° is shown as a caution after analysis.
* New `docs/PARAMETERS.md` explaining every item on the screen.

## 1.2.0 — touch-only operation (XPT2046 / 800×480)
* No keyboard needed anywhere: camera and resolution are now [−]/[+] selectors too; calibration is a large ON/OFF toggle.
* Built-in touch file/folder picker (big rows, page up/down, Up, Home, USB) replaces the system dialogs.
* **Export CSV** writes to a USB stick or the home folder without a save dialog.
* Larger touch targets (all buttons ≥ 34 px high); region-box controls moved beside the result.
* Fixed: a Python-version check showed the window code runs on Python 3.9, 3.11 and 3.12 (Raspberry Pi OS Bullseye/Bookworm/Trixie).

## 1.1.0 — window redesign for the 800×480 screen
* Live camera preview now appears **inside the window** (MJPEG stream drawn on the canvas), not in a separate window.
* Shutter, Scale and Max size are chosen with [−]/[+] selectors (hold to repeat, mouse wheel); no typing.
* Layout fits 800×480 exactly with no scrolling: controls left, large view with Image/Analysed/Live switch,
  result strip below, `<` `>` to move between loaded images. Full-screen automatically on small screens.
* The separate results table was replaced by the image navigator; each image keeps its own result.

## 1.0.0 — Raspberry Pi edition
* Engine split out of the Flutter app; no Flutter/`path_provider` dependency.
* Command-line tool `contact_angle` (analyze / selftest / version), JSON and 34-column CSV output.
* Tkinter desktop window: files, folders, Pi camera, USB webcam, region box, batch table, CSV export.
* Fix: region box now follows the automatic dark-border crop (it was off by the crop offset).
* Installer for 64-bit Raspberry Pi OS; native build with kernel-snapshot fallback.
* Engine is otherwise identical to the validated Flutter build (19 ImageJ drops: mean error 3.2°, bias 0.0°).
