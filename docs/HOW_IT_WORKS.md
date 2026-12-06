# How It Works

This document explains, stage by stage, how a photo becomes a contact angle,
and why each step is there. File names show where each step lives (all under
`lib/core/analysis/`). Numbers quoted here are the constants in the code.

## The idea in one paragraph

A drop on a surface has a left and a right **contact point** where liquid,
solid and air meet. The **contact angle** is the angle between the surface
(the baseline) and the drop's edge at each contact point, measured through the
liquid. The software finds the drop's silhouette, finds the baseline, fits
several mathematical shapes to the outline, reads the angle from each fit,
and combines them robustly.

```mermaid
flowchart LR
    A[Photo] --> B[Prepare]
    B --> C[Find the drop]
    C --> D[Find baseline + contacts]
    D --> E[Fit 4 models]
    E --> F[Calibrate]
    F --> G[Combine + uncertainty]
    G --> H[Result, overlay, CSV]
```

## 1. Prepare the image (`image_processor.dart`)

1. **Decode** the file and apply its EXIF orientation.
2. **Auto-crop dark borders** (screenshots and black stages). The crop is
   skipped if it would leave less than 12 % of the width, 10 % of the height,
   or fewer than 80 px on a side.
3. **Convert to greyscale.** All later steps work on brightness only.
4. **Decide the polarity.** The pipeline expects a *dark drop on a bright
   field*. The image is inverted only when **both** the frame corners and the
   central band (rows 20 to 60 %) are dark. Corners alone are not enough,
   because lens vignetting makes corners dark in perfectly normal photos.

## 2. Find the drop (`segmentation/silhouette_extractor.dart`)

Three strategies are available; a confidence score (usable at 0.55 or more)
and an agreement test choose between them.

| Strategy | Idea | Best for |
| --- | --- | --- |
| `extract` | Global Otsu threshold, then the substrate baseline as the dominant "top of object" level across columns; trace each row's outermost dark pixels | Clean, evenly lit photos |
| `extractBacklitRobust` | Baseline from the most common bright-to-dark transition row; grow the profile upward row by row | Drop and surface of the same darkness, or a bright reflection inside the drop |
| `extractFlatField` | Remove the lighting gradient first, then threshold relative to it | Vignetting, uneven back-light, large dark stage |

### Why flat-field normalisation exists

A single threshold assumes the background is one brightness. Real photos are
brighter in the middle than at the edges, and a large black stage drags the
threshold. Part of the *background* then counts as "object", and the contour is
traced on the wrong thing. `extractFlatField` does the equivalent of ImageJ's
Subtract Background, Threshold, Analyze Particles:

1. Look only at the region **above the baseline** (background, drop, debris).
2. Fit a smooth quadratic brightness surface by iteratively re-weighted least
   squares, rejecting dark outliers (the drop) so they do not bias it.
3. Divide the image by that surface. Background is about 1.0 and the drop is
   near 0. Apply Otsu to the normalised image (limited to 0.30 to 0.80).
4. Label connected regions; keep the **largest one that rests on the baseline**
   and does not touch the left or right edge of the search window.
5. Trace its outer edge row by row at the **sub-pixel half-level** between the
   local drop darkness and the local background.
6. Trim a dosing needle entering at the apex; score confidence from coverage,
   contrast and how circular the upper outline is.

### Arbitration

`image_processor.dart` uses the flat-field result when the older extractors
fail, or when they disagree with it about where the drop is (horizontal overlap
under 60 %, or width or height differing by more than 25 %). Where they agree,
the older, long-validated result is kept. Three baseline estimates (silhouette,
robust and intensity-based) are tried as starting points.

If no silhouette is usable, a **legacy edge pipeline** runs instead: Gaussian
blur, gradient edges at sub-pixel precision (`segmentation/sub_pixel_edge.dart`,
sigma 1.8, thresholds 30/80), border-artifact suppression and contour
extraction (`segmentation/contour_extractor.dart`).

## 3. Baseline and contact points (`geometry/`)

* **Baseline** (`baseline_detector.dart`): the substrate line, possibly tilted.
  Its tilt is reported and the geometry is rotated into a baseline-aligned frame
  (fields named `*_aligned`). Tilts above 20° are treated as implausible.
* **Contact points** (`contact_point_detector.dart`): where the outline meets
  the baseline, with a confidence per side and the local slope of the outline.
* **Symmetry score**: how mirror-like the left and right flanks are. It feeds
  the weighting and the quality flags.

## 4. Four independent fits

| Method | What is fitted | How the angle is read | Accepted when |
| --- | --- | --- | --- |
| Circle | Least-squares circle to the outline | Angle between the baseline and the circle at the baseline | R² at least 0.72 |
| Ellipse | Least-squares ellipse | Tangent of the ellipse at each contact point | R² at least 0.72 |
| Polynomial | Local polynomial of the outline near each contact point | Tangent at the contact point | R² at least 0.70 |
| Young-Laplace (ADSA) | The full axisymmetric drop-shape equation, integrated with fixed-step RK4 and fitted by Nelder-Mead | Slope of the fitted profile where it meets the baseline | Normalised residual at most 0.10 |

The **Young-Laplace** model (`fitting/young_laplace.dart`) is the physically
rigorous one: surface tension balances gravity, controlled by the Bond number.
Here the Bond number is *fitted* from the outline. A separate *physical* Bond
number, `Bo = Δρ·g·R² / γ` (water: Δρ = 998 kg/m³, γ = 0.0728 N/m), is reported
for reference using the pixel scale.

A method that fails its test is marked invalid with a reason and excluded.

## 5. Angle calibration (`calibration/angle_calibration.dart`)

Each method's angle passes through a monotone piecewise-linear profile from
`assets/calibration/angle_calibration_profile.json` **before** combining.
It is identity below 144° and adds up to +8.3° from 147°, because contour-based
fits read lower than ImageJ LB-ADSA on near-spherical drops. The loader rejects
a profile whose residual exceeds 4.5° or whose correction exceeds
`max_correction_deg`, and falls back to identity.

## 6. Combine the methods (`fitting/ensemble_calculator.dart`)

1. Take the median of the valid method angles.
2. Weight each method by a **Tukey biweight** of its distance from the median,
   so a method that strays far counts almost nothing (weight 0.03).
3. Scale by the method's R², its contact confidence and the symmetry score.
4. When the Young-Laplace fit is near-perfect it **anchors** the ensemble
   instead of being treated as an outlier.
5. Left and right ensemble angles are produced with the same weighting scheme;
   the final angle is the combined ensemble value.

## 7. Uncertainty

The combined value is the root-sum-square of five parts, limited to 0.25° to 20°:

| Part | Source |
| --- | --- |
| Bootstrap | 100 resamples of the contour using a circular **moving-block** bootstrap, which respects the fact that neighbouring edge points are correlated |
| Method disagreement | Spread between the valid methods |
| Edge | Sub-pixel edge localisation quality |
| Contact | `0.15 + 1.65 × (1 − best contact confidence)`, kept within 0.15° to 1.8° |
| Baseline | `(1 / contact half-width in px) × σ_baseline` converted to degrees |

The baseline term follows from the geometry of a spherical cap: the angle
changes by `1/(R·sin θ)` radians per pixel of baseline error, which is about
0.7° per pixel at 120° but about 1.8° per pixel at 160° for a 95 px drop. This
is why high-angle results are the least certain.

## 8. Physical units

`ScaleCalibration(metersPerPixel, relativeUncertainty, source)` converts pixels
to millimetres. Without it the code looks for metadata (EXIF or PNG physical
size) and otherwise assumes **10 µm per pixel**, and says so ("approximate").
Angles never depend on the scale; only the drop radius and Bond number do.

## 9. Output

The result map (see [API Reference](API_REFERENCE.md)) holds the angles,
uncertainty parts, per-method details, baseline and contact data, quality flags
and a surface class: complete wetting below 10°, hydrophilic below 90°,
hydrophobic below 150°, superhydrophobic from 150°. An annotated PNG shows the
baseline, contact points and fitted curves.

## 10. What can go wrong

| Failure | Cause | Defence |
| --- | --- | --- |
| Contour on background | Uneven light, large dark stage | Flat-field segmentation, region box |
| Image inverted | Dark corners from vignetting | Corners AND central band must be dark |
| Wrong baseline | Mirror reflection under the drop | Three baseline estimates, reflection handling, quality flags |
| Over-confident number | Correlated edge noise | Block bootstrap, method disagreement term |
| Large error near 180° | Geometry amplifies 1 px errors | Baseline uncertainty term, `high_angle_regime` flag |

## Further reading

Young (1805); Bashforth and Adams (1883); Rotenberg, Boruvka and Neumann
(1983) on ADSA; Stalder et al. (2006, 2010) on DropSnake and LB-ADSA; Otsu
(1979) on thresholding; Sternberg (1983) on background subtraction;
Vuckovac et al., *Soft Matter* (2019), on uncertainties in goniometry. Details
are approximate, so verify them before citing.
