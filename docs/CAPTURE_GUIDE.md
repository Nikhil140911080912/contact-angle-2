# Capture Guide — Back-lit Sessile-Drop Imaging

How to capture camera images that approach lab-goniometer accuracy. The physics
of the accuracy gap between a phone and a ₹15-lakh Krüss/Biolin/ramé-hart unit is
**almost entirely in the optics and alignment, not the sensor** — those units
reach ±0.1° with a ~1 MP monochrome camera. So the wins below are about geometry,
lighting, and exposure, which the Pi window's capture controls help you set.

## The rig (what you already have)
LED panel → drop on the X/Z stage → camera (Pi camera module or USB webcam) on the mount, viewed **side-on**. Keep
all three centred on one horizontal axis.

## The five things that matter (in order of impact)

1. **Level the optical axis with the baseline (anti-parallax).** The camera must
   look at the drop edge-on, not down or up at it. Even a few degrees of tilt
   biases the baseline and both contact points. Use the live preview (the **Live preview** button, shown inside the window) and line the substrate edge up with the
   horizontal axis of the preview window. This is the single
   biggest error source after the reference itself.
2. **Uniform, bright back-light.** Put the LED panel directly behind the drop and
   **diffuse it** (one sheet of paper/diffuser) so the background is an even
   bright field. The sub-pixel edge is taken at the **50%-intensity crossing**
   between bright background and dark drop — any vignetting/gradient shifts that
   crossing unevenly around the contour. Block room light; use only the backlight.
3. **Expose DOWN — never clip the highlights.** Bias exposure to about **−1 EV**
   (use a fixed, short shutter). The bright field should sit *just below*
   pure white and the drop should be solidly dark. Over-exposure blooms the
   highlights into the drop and eats the edge. This preserves the crisp bright→dark
   ramp the detector needs.
4. **Lock focus.** Focus once on the drop and fix it (Pi autofocus modules: set a lens position; USB webcams: disable autofocus with `v4l2-ctl -c focus_automatic_continuous=0`). Autofocus
   hunting changes the magnification between shots. A telecentric lab lens keeps
   scale constant; a small camera can't, so at least freeze it.
5. **Shoot from farther with crop, not close-up wide.** Place the camera
   **~15–20 cm** back and let the drop fill a good fraction of the frame (crop/
   optical zoom). Greater distance makes the chief rays more parallel → less
   near/far perspective error across the ~1–3 mm drop (poor-man's telecentricity).

## Camera settings (the window exposes resolution and the **Camera sliders**: shutter, gain, brightness, contrast, sharpness, exposure comp.)
| Setting | Value | Why |
|---|---|---|
| Focus | Manual/locked (tap drop) | AF hunting changes scale |
| Exposure | fixed shutter (the **Shutter** slider), no clipping | preserve the 50% edge, avoid blooming |
| ISO | lowest (50–100) | noise jitters the sub-pixel edge |
| Shutter | 1/125–1/500 s static; ≥1/1000 s dynamic | sharpness / freeze contact line |
| White balance | fixed/manual | AF-WB shifts the edge intensity ramp |
| Resolution | maximum (RAW/DNG if available) | more edge pixels; linear intensity |
| HDR / AI-scene / beauty | **OFF** | tone-mapping/sharpening warps the edge |
| Flash | **OFF** | destroys the silhouette |
| Aspect | 4:3 | uses the full sensor |

## Framing
Drop centred, filling ~50–80% of frame width, with **both** triple-points and the
drop's reflection/baseline visible (the reflection is used to pin the true
baseline). Use a timer/remote so tapping doesn't shake the rig.


## The one thing the software cannot do without: the surface

The contact angle is measured between the drop outline and the **surface line** (baseline). The photo must show the
surface as a band or sharp edge next to the drop, with the drop touching it. A drop photographed with no surface in
the picture (for example a bright background all around, or the surface below the frame) gives *"No angle could be
measured"*. The **Check** button and the live status line (`surface NOT VISIBLE`) warn about this before you analyse.

## Quick setup routine (Pi camera)

1. Place the drop on the surface, backlight on, camera level with the surface.
2. **Live preview**: centre the drop, make it span 20–50 % of the width, surface visible; turn the focus ring until the
   status says `focus good`.
3. **Tune**: finds a good shutter and takes a photo; read the **Photo check** message.
4. If it says *OK* → **ANALYSE**. Otherwise fix what it says and press **Capture** (or **Tune**) again.
5. Optionally set **Scale** (µm per pixel) for radius/Bond number.

## Raspberry Pi camera quick reference

| Camera | Command the window runs | Notes |
|---|---|---|
| Pi Camera Module (CSI) | `rpicam-still -n -t 2000 --width W --height H -o file.jpg` (`libcamera-still` on older OS) | add `--shutter µs --gain 1` for repeatable exposure |
| USB webcam | `fswebcam -d /dev/video0 -r WxH --no-banner -S 15 file.jpg` or `ffmpeg -f v4l2 ...` | `-S 15` skips frames while exposure settles |

Only one program can use the camera at a time: close the live preview before capturing
(the window does this for you).

## Realistic expectation
With the above, peer-reviewed back-lit camera setups match a Krüss unit **within
~1°** on static angles and **±2–3°** on dynamic ones. This pipeline currently
validates at:

| Check | Result |
|---|---|
| 12 PFOTES drops (111–135°) vs LB-ADSA | mean error ≈ 1.5° |
| Exact synthetic spherical caps | mean error ≈ 0.12° |
| 19 near-spherical drops (≈160°) vs ImageJ LB-ADSA | mean error ≈ 3.2° |

Capture quality, not the algorithm, is therefore the main limit below ~135°.

## Superhydrophobic drops (above ~150°)
Near-spherical drops touch the surface over a tiny footprint, so the angle is far
more sensitive to the baseline: for a drop of radius R (pixels),
**1 px of baseline or edge error ≈ 1/(R·sin θ) rad** — about 0.7° at 120° but about
1.8° at 160° for R ≈ 95 px. Practical consequences:

* Keep the **substrate edge exactly horizontal in the preview** and the camera
  level; this matters most at high angles.
* Fill more of the frame with the drop (larger R in pixels reduces the error).
* Take **3–5 frames** (capture several times) and average them; single readings scatter by about ±2.4°.
* The segmentation now tolerates a smooth lighting gradient or vignette, but a
  **clipped or hot-spot** background still destroys the edge — keep exposure down.

## Sources
Krüss DSA, Biolin Attension Theta, ramé-hart 190/290, DataPhysics OCA spec sheets
(±0.1° accuracy, monochrome LED backlight, telecentric-lens option); DropletLab
smartphone contact-angle guides; Nature Sci. Reports 2023 (ML orthogonal-camera
goniometry). Telecentric-lens theory: opto-e.com, vision-doctor.com.


## Getting a sharp silhouette with the Pi Camera Module Rev 1.3 (step by step)

Software cannot create edge detail that the lens and the light did not deliver, so most of the work is physical.
Measured on simulated captures (see [QUALITY_TESTING.md](QUALITY_TESTING.md)): **exposure matters more than focus.**
A saturated, glowing back-light gave errors of 50–140° or no result at all, whereas defocus blur of up to about 3 px (an
edge transition roughly 8 px wide at 1600 px image width) cost less than 4°, and heavy blur (12 px) cost 3–14°.
Sharp focus still matters most for small drops, because the error scales with 1 / (drop size in pixels).

**What a poor photo looks like:** a bright back-light patch that is pure white with a coloured glow around it
(*bloom*), and a drop that is a small, fuzzy dark bump. The glow means the back-light is saturated; the fuzziness
means the lens is out of focus for that distance.

1. **Focus (largest effect).** The Rev 1.3 lens is fixed-focus, set at the factory for roughly 1 m and then glued.
   For a drop a few centimetres away it must be unscrewed (counter-clockwise) a little; use the small plastic
   lens-focus tool or tweezers, breaking the glue first. Method:
   * Put something with a sharp edge (a razor blade edge, a ruler mark, or the surface edge) exactly where the drop
     will be, press **Live preview** and set **Zoom** to 3–4×.
   * Turn the lens in quarter turns, pausing after each, and watch the status line: **focus N (best M)**. Stop where
     N reaches M and the word says *good*. Secure the lens with a tiny dab of nail varnish.
   * The depth of field is very shallow at close range (about a millimetre). Use the stage's translation to place
     the drop in the focal plane, and keep the camera axis perpendicular to the drop's side view.
2. **Magnification.** The drop should be 30–50 % of the frame width. Move the camera closer first (it has no
   optical zoom); use **Zoom / pan** for the rest. A clip-on macro lens (+10 dioptre) is the cheap hardware upgrade
   if the bare lens cannot focus close enough.
3. **Back-light.** One evenly lit, diffuse area directly behind the drop, larger than the drop and its reflection.
   Put a diffuser (tracing paper, baking paper, opal acrylic) 1–3 cm in front of the LED panel. Do not let the LED
   or its reflection hit the lens; shield stray light with black card or a tube.
4. **Exposure.** The bright background should be light grey (about 200–230), **never pure white**, and the drop
   black. Press **Tune** (it now rejects any shutter that saturates the back-light and tries shutters from 300 µs).
   If it still looks glowing, lower the LED brightness or the shutter. Keep **Gain** at 1.0.
5. **Sliders for this job:** Gain 1.0, Sharpness 0 (in-camera sharpening makes bright halos that move the edge),
   Contrast 1.0, Brightness 0, Shutter fixed. Use **Reset sliders** if unsure.
6. **Surface line.** Make the surface exactly horizontal in the picture. A shiny surface produces a mirror image of
   the drop below the line; a camera that is exactly level with the surface makes the mirror image merge into the
   baseline.
7. **Check before analysing.** Capture, read the **Check** message, and only then press ANALYSE. A good result has a
   left/right difference below about 3° and the four fits within a few degrees of each other.
