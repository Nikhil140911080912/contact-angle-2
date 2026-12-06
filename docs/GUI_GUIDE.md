# The window, control by control

Start: `bash scripts/run_gui.sh` or *Menu → Education → Contact Angle Analyzer*.

The window is designed for the **800×480** Raspberry Pi touch screen: everything is visible at once, nothing
scrolls, and no typing is needed. On a screen of that size it opens full-screen (press **Esc** to toggle;
**Exit** button bottom-right closes it). On a bigger monitor it opens as an 800×480 window.
Options: `bash scripts/run_gui.sh --windowed` or `--fullscreen`.

```
┌────────────┬──────────────────────────────────────────────┐
│ Open image │ [Image][Analysed][Live]        [<] name (1/5) [>] │
│ Open folder│ ┌──────────────────────────────────────────┐ │
│ [−] camera │ │                                          │ │
│ [−] size   │ │  image / fitted result / live camera     │ │
│ Preview Cap│ │  (drag a box here on the Image view)     │ │
│ [−] shutter│ └──────────────────────────────────────────┘ │
│ [−] scale  │  161.3° ± 5.7°              Box: whole [Clear box] │
│ [−] max px │  left/right, four fits, surface, radius      │
│ calib ON   │  first caution (red)                         │
│ ANALYSE All│                                              │
│ Cancel CSV │                                              │
├────────────┴──────────────────────────────────────────────┤
│ status line                              [progress] [Exit]│
└───────────────────────────────────────────────────────────┘
```

## Touch only — no keyboard needed

Every control works with a finger (the XPT2046 touch panel acts as a mouse):

* **[−] value [+] selectors** for *camera, resolution, shutter, scale and max size*. Tap for one step, **hold**
  to repeat (it speeds up the longer you hold), or use a mouse wheel if you have one. No text boxes anywhere.
* **Open image / Open folder** use a built-in touch picker: big rows, **▲ Page up / ▼ Page down** buttons
  (no scrollbars), **↑ Up**, **Home** and **USB** shortcuts. Tap a folder to enter it, tap an image to select it,
  then **Open** (in folder mode: **Use this folder**).
* **Export CSV** needs no file-name dialog: it saves `contact_angle_results_<date_time>.csv` to a **USB stick** if
  one is mounted (`/media/<user>/…`), otherwise to the **home folder**, and tells you which.
* **ImageJ calibration** is a big green ON/OFF toggle.
* The keyboard is never required. (**Esc** toggles full-screen, if a keyboard is attached.)

| Selector | Choices |
|---|---|
| **Camera** | detected Pi camera / USB webcams |
| **Resolution** | The OV5647 (Camera Module Rev 1.3) modes: 640×480, 1296×972, 1280×720, 1920×1080, 2592×1944 |
| **Camera sliders** | Opens six touch sliders: Shutter (Auto, 200–66000 µs), Gain, Brightness, Contrast, Sharpness, Exposure comp. Used for preview and capture; see [PARAMETERS.md](PARAMETERS.md). |
| **Scale** | *Off (10)* = uncalibrated, then 1–10 µm/px in 0.5 steps, 11–30 in 1s, 32–100 in 2s |
| **Max size** | 800, 1000, 1200, **1600**, Full size (pixels; wider images are shrunk before analysis) |

## Left column
* **Open image / Open folder** — a single file, or all images of a folder (use `<` `>` to step through them).
* **Camera selector** — `Pi camera`, `USB cam (…)`. *No camera* = none detected.
* **Resolution selector** — capture size and aspect ratio (16:9 or 4:3).
* **Live preview** — shows the camera **inside the window** (Live view), with the chosen shutter and the same aspect
  ratio as the capture size. Press again (*Stop preview*) to stop it.
* **Capture** — stops the preview (the camera can serve only one program), takes the photo at the chosen
  resolution, saves it in the session folder and shows it.
* **Scale / Max size / ImageJ-matching calibration** — see [USAGE.md](USAGE.md). Max size 1600 keeps full accuracy;
  1000 is faster but moves angles by about ±1–1.5°.
* **Box / Clear box** (right, above the result text) — region box drawn by dragging a finger on the *Image* view. See the limitation in [USAGE.md](USAGE.md).
* **Check / Tune** (top, beside *Live*) — **Check** tells you in plain words what would stop the analysis for the current photo
  (surface not visible, blur, contrast, drop size …); it also runs after every capture and after a failed analysis.
  **Tune** (Pi camera) tries several shutter times, picks the best, sets **Shutter** and captures a checked photo.
  Full explanation of every item: [PARAMETERS.md](PARAMETERS.md).
* **ANALYSE** — analyses the shown image. **All** — analyses every loaded image (whole image, no box).
  **Cancel** stops it. **Export CSV** saves the session's results (see above). The bar in the status line shows batch progress.

## Right side

* **Image / Analysed / Live** — what the large view shows. After an analysis it switches to *Analysed*
  (fitted outline, baseline, contact points).
* **< name (n/N) >** — move through the loaded images; each image remembers its result.
* **Result strip** — angle ± uncertainty, left/right, the four individual fits, surface type, radius, time,
  and the first caution (red). Several cautions are summarised as "(+n more)".

## Files

`~/contact_angle_sessions/<date_time>/` — `captures/`, `annotated/`, `results.csv` (all analyses of the session).
