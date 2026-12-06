# Glossary

| Term | Meaning |
| --- | --- |
| **Sessile drop** | A drop resting on a surface, viewed from the side |
| **Contact angle (θ)** | Angle between the surface and the drop's edge at the contact point, measured through the liquid |
| **Contact point / triple point** | Where liquid, solid and air meet; one on each side |
| **Baseline** | The line of the solid surface in the image; angles are measured against it |
| **Baseline tilt** | Angle of the baseline relative to the image's horizontal |
| **Hydrophilic / hydrophobic / superhydrophobic** | Water contact angle below 90°, 90° to 150°, and 150° and above (this app also reports under 10° as complete wetting) |
| **Hysteresis** | Strictly, the difference between advancing and receding angles. The app's "Hysteresis" is only the left-right difference of one static drop |
| **Back-lit** | Light placed behind the drop so it appears as a dark silhouette |
| **Silhouette** | The drop's dark outline against the bright background |
| **ROI (region of interest)** | The box you draw to restrict the search to the drop |
| **Otsu threshold** | An automatic brightness threshold that best separates two groups of pixels |
| **Flat-field normalisation** | Dividing an image by a smooth model of its background brightness so a single threshold works |
| **Sub-pixel edge** | An edge position estimated to a fraction of a pixel |
| **Contour** | The list of points along the drop's outline |
| **Circle / ellipse fit** | Least-squares shapes fitted to the contour; the angle is read where they meet the baseline |
| **Local polynomial tangent** | A polynomial fitted near a contact point; its slope gives the angle |
| **Young-Laplace equation** | Describes the shape of a drop under surface tension and gravity |
| **ADSA** | Axisymmetric Drop Shape Analysis: fitting the Young-Laplace shape to the outline |
| **LB-ADSA** | The low-Bond-number variant, implemented as an ImageJ plugin; the reference tool used here |
| **Bond number (Bo)** | Ratio of gravity to surface tension: `Δρ·g·R² / γ`. Small for small drops |
| **Ensemble** | The combination of the four method results into one angle |
| **Tukey biweight** | A weighting that gives almost no influence to values far from the median |
| **Bootstrap (moving-block)** | Resampling the contour in contiguous blocks to estimate uncertainty while respecting correlated neighbours |
| **R²** | Fit quality from 0 (none) to 1 (perfect) |
| **Calibration profile** | A monotone map from the raw angle to the reference scale (ImageJ LB-ADSA) |
| **Leave-one-out error** | Error measured by training without each sample in turn, an honest estimate of generalisation |
| **PFOTES** | The coated-surface drops in `data/validation/pfotes/` |
| **ImageJ** | The open image-analysis program whose LB-ADSA plugin provides the reference angles |
| **Part file** | A Dart file declared `part of` another; it shares that library's private members |
