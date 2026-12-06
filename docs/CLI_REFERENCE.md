# Command-line reference

```
contact_angle analyze <image|folder>... [options]
contact_angle selftest [--data-dir DIR]
contact_angle version
```

Results go to **stdout**; progress and `--verbose` engine logs go to **stderr**
(lines `PROGRESS i/n path`). Exit code: `0` all images measured, `1` at least one failed, `2` bad usage.

## `analyze` options

| Option | Meaning | Default |
|---|---|---|
| `--roi L,T,R,B` | drop region in pixels of the **original** photo | whole image |
| `--scale-um-per-px V` | pixel size in µm | 10 (uncalibrated) |
| `--scale-uncertainty F` | relative uncertainty of the scale (0.02 = 2 %) | 0 |
| `--max-width N` | shrink images wider than N px first (0 = never) | 1600 |
| `--no-calibration` | skip the ImageJ-matching correction (raw fit angle) | calibration on |
| `--calibration FILE` | use another profile JSON | `assets/calibration/…json` |
| `--out-dir DIR` | where annotated PNGs go (`<name>_annotated.png`) | `./contact_angle_out` |
| `--csv FILE` | create/append 34-column CSV | off |
| `--json` | one JSON object per image on stdout | human text |
| `--verbose` / `--quiet` | engine log to stderr / only `file<TAB>angle` | normal |

A folder argument analyses all `.jpg .jpeg .png .bmp .tif .tiff .webp` files in it, sorted by name.
Calibration search order: `--calibration`, `$CONTACT_ANGLE_CALIBRATION`, `assets/calibration/` next to the
executable or one level up, then the current directory.

## Examples

```bash
build/contact_angle analyze drop.jpg
build/contact_angle analyze runs/2026-12-05/ --csv day.csv --out-dir day_png --quiet
build/contact_angle analyze drop.jpg --json | python3 -c "import sys,json; print(json.loads(sys.stdin.readline())['angle_numeric'])"
```

## JSON fields (main ones)

`filename`, `angle_numeric`, `uncertainty_numeric`, `angle_left`, `angle_right`, `theta_circle`,
`theta_ellipse`, `theta_poly`, `theta_young_laplace`, `r_squared_*`, `uncertainty_bootstrap|method|edge`,
`bond_number_fit|physical`, `drop_radius_px|mm`, `scale_is_calibrated`, `scale_source`, `pixel_size_um`,
`surface_type`, `contour_count`, `baseline_y`, `baseline_tilt`, `quality_flags[]`, `method_weights{}`,
`angle_calibration_source`, `annotated_path`, `text` (human summary), plus CLI additions
`source_path`, `analysis_scale_factor`, `original_width_px/height_px`, `elapsed_seconds`.
NaN/Infinity are written as `null`.

## CSV columns

Identical to the Flutter app's export: `timestamp, source_file, angle_deg, angle_scientific,
uncertainty_deg, uncertainty_scientific, circle_deg, ellipse_deg, poly_deg, young_laplace_deg,
angle_left_deg, angle_right_deg, hysteresis_deg, r2_circle, r2_ellipse, r2_young_laplace,
uncertainty_bootstrap_deg, uncertainty_method_deg, uncertainty_edge_deg, bond_number_fit,
bond_number_physical, bond_number_physical_uncertainty, drop_radius_px, drop_radius_mm,
scale_calibrated, scale_relative_uncertainty, scale_source, pixel_size_um, meters_per_pixel,
surface_type, contour_points, baseline_y, baseline_tilt_deg, annotated_path`.
(`hysteresis_deg` is only |left − right|, not advancing/receding hysteresis.)

## `selftest`

Runs the images listed in `data/selftest/expected.csv` and checks each angle is within its tolerance
of the reference (ImageJ LB-ADSA or PFOTES LB-ADSA). Prints `Self-test OK` and exits 0, or `FAILED`
and exits 1. Use it after every install or update.
