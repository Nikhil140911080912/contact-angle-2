# Using the analyzer

## The measurement in five steps

1. **Set up the shot** ([CAPTURE_GUIDE.md](CAPTURE_GUIDE.md)): back-lit, side-on, **with the surface visible beside the
   drop**. Press **Live preview** and focus until the status says *focus good*; press **Tune** to pick the shutter
   automatically (Pi camera). **Tune** also takes the photo and **Check** tells you if it will work.
   Or open an existing photo.
2. **Open** the photo (`Open image`) — or press `Live preview` to frame and focus the drop inside the window, then `Capture`.
3. *(Optional)* **Draw a box** around the drop (drag on the *Image* view). Usually unnecessary — see the note below.
4. *(Optional)* Set the **Scale** (µm per pixel) with the [−]/[+] selector if you want a real drop radius / Bond number.
5. **ANALYSE.** Read the angle and `±` uncertainty, and *look at the Analysed view*: the fitted
   outline and baseline must sit on the drop.

## Reading the result

* **Angle ± uncertainty** — final ensemble angle after the ImageJ-matching correction; the
  uncertainty combines bootstrap scatter, disagreement between the four methods, edge and baseline error.
* **Left / right** — the two contact angles; a difference above about 8° usually means a tilted
  substrate, a box that includes other objects, or a drop that is not symmetric.
* **Circle / Ellipse / Polynomial / Young–Laplace** — the four individual fits; large spread = low trust.
* **Cautions** — plain-language warnings; take them seriously.

The angle does **not** depend on the pixel size. Only drop radius and Bond number do. Without a
calibration the pixel size is assumed to be 10 µm/px and results are marked *not calibrated*.

## Measuring a pixel size

Photograph an object of known width in the same plane, same zoom and focus (a 1 mm wire, a ruler), measure
it in pixels, and compute `µm per pixel = width_µm / width_px`. Keep zoom and distance fixed afterwards.

## When to use the region box

Leave it off for a single drop on a clean back-lit background. Use it only when the whole-image run
latches onto something else (a second drop, a mark, a needle).

> **Known limitation:** on some clean ≈160° images with a bright reflection inside the drop, adding a box
> can *worsen* the result (one test photo went from 163° to 93° with any box). Always compare with the
> run without a box and trust the Analysed tab.

## Several photos / repeatability

Take 3–5 photos of the same drop condition and average. Single readings scatter by about ±2.4° near 160°.
Use `Open folder` + `All`, then `Export CSV`.

## Where files go

`~/contact_angle_sessions/<date_time>/` — `captures/` (camera photos), `annotated/` (fitted images),
`results.csv` (34 columns, every analysis of the session). **Export CSV** copies it to a USB stick (if mounted) or your home folder.

## Command line instead of the window

```bash
build/contact_angle analyze photo.jpg --scale-um-per-px 12.5 --csv results.csv
```
See [CLI_REFERENCE.md](CLI_REFERENCE.md).
