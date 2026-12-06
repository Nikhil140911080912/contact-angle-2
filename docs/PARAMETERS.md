# What every item on the screen does

## Image source (top-left)

| Item | What it does |
|---|---|
| **Open image** | Pick one existing photo with the touch picker. |
| **Open folder** | Load every image in a folder for batch work. |
| **`<` name n/N `>`** | Step through loaded images. `2/5` = second of five. Each image remembers its own result. |

## Camera

| Item | What it does | Typical setting |
|---|---|---|
| **Camera** (`Pi camera`, `USB cam`) | Which camera tool to use. | Pi camera |
| **Resolution** (`1920×1080 16:9`) | Size of the captured photo. More pixels on the drop = finer edge, but slower analysis (the engine shrinks to *Max size* anyway). 4:3 sizes use the whole sensor (wider field); 16:9 crops it. | 1920×1080, or 2592×1944 for a small drop |
| **Live preview** | Streams the camera into the window so you can frame and **focus** by eye. The status line shows `bg` (brightness), `focus good/soft/BLURRY`, and `surface ok / NOT VISIBLE`. | Use until focus says *good* |
| **Capture** | Takes the photo at the chosen resolution and shutter, then runs **Check** on it automatically. | |
| **Shutter** (now a slider under *Camera sliders*) | Exposure time. **Auto** lets the camera decide (brightness then changes with the scene). A fixed value (µs, e.g. 8000 = 1/125 s) gives **repeatable** brightness between photos. When a shutter is fixed, the gain is also fixed at 1.0 (lowest noise). Too short = dark; too long = white-out and blur. | A value where the background is bright but not pure white — use **Tune** |

## Analysis settings

| Item | What it does | Effect on the result |
|---|---|---|
| **Scale** (`Off (10)` or µm/px) | The size of one pixel in micrometres. Measure once with an object of known size (`µm/px = width_µm ÷ width_px`) at the same zoom and distance. | **Does not change the angle.** Only drop radius (mm) and Bond number. *Off* assumes 10 µm/px and marks results "not calibrated". |
| **Max size** (800…1600, Full) | Photos wider than this are shrunk before analysis. | Smaller = faster on the Pi but angles shift about ±1–1.5° at 1000 px, up to ~3.5° at 800 px. 1600 keeps full accuracy (about 27 s per image on a Pi 3B+, measured). |
| **ImageJ calibration ON/OFF** | Applies the correction that makes this software agree with ImageJ LB-ADSA on high-angle drops. | Active only above ~144°; below that it changes nothing. OFF shows the raw fit angle. Keep ON to compare with your ImageJ numbers. |
| **Box / Clear box** | Optional region box (drag on the *Image* view) restricting the search to the drop. | Usually leave off. A box can make some clean photos worse. |

## Buttons that do work

| Item | What it does |
|---|---|
| **ANALYSE** | Analyses the image on screen. Takes ~15–40 s on a Pi 3B+. |
| **All** | Analyses every loaded image (whole image, no box). |
| **Cancel** | Stops a running analysis. |
| **Export CSV** | Copies the session's results (34 columns) to a USB stick if mounted, else to your home folder. |
| **Check** | Inspects the *current* photo and tells you in plain words what would stop the analysis (see below). Takes under a second. |
| **Tune** | Pi camera only: takes a short series of test shots at different shutter times with fixed gain, picks the exposure with the widest brightness range that is not saturated, sets **Shutter** to it, takes a full-size photo with it and checks that photo. ~10–20 s. Keep the drop and backlight in place. Then press **ANALYSE**. |
| **Image / Analysed / Live** | What the big area shows: your photo, the fitted result (outline, baseline, contact points), or the live camera. |
| **Exit** | Closes the program. |

## Photo check messages

| Message | Meaning / fix |
|---|---|
| ✗ **Surface not visible** | The angle is measured between the drop outline and the *surface line*. If the surface isn't in the picture as a band or sharp edge next to the drop, there is nothing to measure against and the analysis returns "No angle could be measured". Lower/level the camera so it looks along the surface, with the drop touching it. |
| ✗ **No drop found** / **Drop touches the side** | Centre the drop, in front of the backlight, with margin on both sides. |
| ✗ **Almost no contrast** | Drop not back-lit, or the image is all black/white. Use a diffuse panel behind the drop; press **Tune**. |
| ✗ **Drop edge is blurry** / ! *slightly soft* | Refocus using **Live preview** until it says *focus good*; steady the camera. |
| ! **Contrast low / dim / saturated** | Adjust the shutter (or press **Tune**). |
| ! **Drop small / large** | Aim for the drop to span 20–50 % of the picture width. |
| ✓ **Photo check: OK** | Nothing found that would stop the analysis. Press **ANALYSE**. |

The check is a quick screening on a small copy of the photo. It cannot guarantee accuracy; it catches the common capture mistakes.

## Result strip

| Item | Meaning |
|---|---|
| **161.3° ± 5.7°** | Final contact angle ± combined uncertainty (bootstrap scatter, disagreement between the four fits, edge, baseline). |
| **Left / right (Δ)** | The two contact angles and their difference. Δ above ~8° usually means a tilted surface or a drop that isn't symmetric. |
| **Circle / Ellipse / Poly / Y-L** | The four independent fits (circle, ellipse, local polynomial tangent, Young–Laplace). If they disagree strongly, trust the result less. |
| **Superhydrophobic / Hydrophobic …** | Class from the angle. |
| **R … mm** | Drop radius (needs *Scale* to be meaningful). |
| **Time** | Analysis time. |
| **Scale calibrated / not** | Whether *Scale* was set. |
| **Red line** | The first caution from the analysis (e.g. high-angle sensitivity above 150°, or surface tilt above 2°). |

## Status line (bottom)

Shows what is happening, the live brightness/focus/surface readout, or an error; the small bar at the right shows batch progress.


## Camera sliders (Pi Camera Module Rev 1.3, OV5647)

Open with **Camera sliders** in the left column; the panel replaces the result strip while open. Values persist
in `~/.config/contact_angle/camera_settings.json`. With Live preview on, release a slider and the preview restarts
(rpicam cannot change settings while it runs).

| Slider | Range / default | What it does | Suggested use |
|---|---|---|---|
| **Shutter** | Auto, 200–66000 µs, log | Exposure time. Auto = camera decides. Fixed = repeatable brightness. | Fix it (use **Tune**), background bright but not pure white |
| **Gain** | 1–16, default 1 | Analogue amplification (like ISO). Adds noise. | Keep at 1.0; raise only if 66 ms shutter is still too dark |
| **Brightness** | −0.5…0.5, default 0 | Offsets the picture after capture. | Leave 0; prefer shutter |
| **Contrast** | 0.5–2, default 1 | Stretches dark vs bright. | 1.0–1.3 if the drop edge looks weak |
| **Sharpness** | 0–4, default 1 | In-camera edge enhancement. | 0 for most faithful edges (halos can shift the edge) |
| **Exp. comp.** | −3…3, default 0 | Brightens/darkens when Shutter is *Auto*. | Only with Auto shutter |

The Rev 1.3 camera has a **fixed focus lens**: there is no software focus. Turn the lens ring (small plastic tool or
the lens-focus tool) while watching the Live preview focus message. Typical focus distance is ~1 m from the factory;
for a close drop you must unscrew the lens a little. Full sensor mode is 2592×1944 (≈15 fps at most).

### Zoom / pan page

| Slider | Range / default | What it does |
|---|---|---|
| **Zoom** | 1–8×, default 1 | Magnifies a window of the sensor. At N× the window holds 2592/N real pixels across, which is what the analysis gets. Zoom does **not** fix blur: focus must still be set with the lens ring. |
| **Pan X / Pan Y** | 0–1, default 0.5 | Moves the window left/right and up/down. Put the drop and the surface line in the middle of the live view. |

Suggested routine: Live preview → Zoom ≈ 2–4× and pan until the drop fills about half the frame → turn the lens ring
until the status line says *focus good* → **Tune** → Capture → ANALYSE.

**Why a capture can come out all white although the preview looked fine:** with *Shutter = Auto* and a small bright
back-light in a dark surround, the camera's auto-exposure keeps brightening the picture and the bright patch
saturates; a high *Gain* (e.g. 16) makes it worse and adds noise. Reset the sliders, press **Tune** (fixed shutter,
gain 1.0) and keep *Gain* near 1.
