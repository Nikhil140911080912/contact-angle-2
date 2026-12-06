#!/usr/bin/env python3
"""Train / refresh assets/calibration/angle_calibration_profile.json from
(app angle, reference angle) pairs, e.g. ImageJ LB-ADSA 'Contact angle (Canvas)'.

USAGE
  1. Make the app output UNCALIBRATED angles: temporarily copy
     assets/calibration/angle_calibration_profile.identity.json over
     assets/calibration/angle_calibration_profile.json, then run the app on
     your images and record the final angle.
  2. Make pairs.csv with header:  raw_deg,reference_deg   (one row per image)
  3. python tool/train_calibration.py pairs.csv  [-o out.json]

MODEL (deliberately conservative - it refuses to over-fit)
  * identity below the region where you have data,
  * a short linear ramp, then a constant offset (hockey-stick) when the data
    span < 25 deg (e.g. only superhydrophobic drops),
  * isotonic (monotone) piecewise-linear fit when the data span >= 25 deg.
  Leave-one-out RMS is reported and written into the profile as
  residual_std_deg; the app ignores a profile whose value is > 4.5 deg.
Requires only numpy.
"""
import argparse, csv, json, datetime
import numpy as np

def hockey(x, y, r0, w):
    t = np.clip((x - r0) / w, 0, 1)
    c = float(np.sum(t * (y - x)) / max(np.sum(t * t), 1e-9))
    return c, x + c * t

def fit_hockey(x, y):
    best = None
    for r0 in np.arange(max(x.min() - 12, 0), x.min() + 1, 1.0):
        for w in (3.0, 5.0, 8.0):
            c, p = hockey(x, y, r0, w)
            rms = float(np.sqrt(np.mean((p - y) ** 2)))
            if best is None or rms < best[0]:
                best = (rms, r0, w, c)
    return best

def loocv_hockey(x, y):
    errs = []
    for k in range(len(x)):
        m = np.arange(len(x)) != k
        _, r0, w, c = fit_hockey(x[m], y[m])
        errs.append(x[k] + c * np.clip((x[k] - r0) / w, 0, 1) - y[k])
    return float(np.sqrt(np.mean(np.square(errs))))

def pava(y):
    y = list(map(float, y)); w = [1.0] * len(y); i = 0
    out = [[v, wt] for v, wt in zip(y, w)]
    res = []
    for v, wt in out:
        res.append([v, wt])
        while len(res) > 1 and res[-2][0] > res[-1][0]:
            v2, w2 = res.pop(); v1, w1 = res.pop()
            res.append([(v1 * w1 + v2 * w2) / (w1 + w2), w1 + w2])
    fitted = []
    for v, wt in res: fitted += [v] * int(round(wt))
    return np.array(fitted)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("csv"); ap.add_argument("-o", default="angle_calibration_profile.json")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.csv)))
    x = np.array([float(r["raw_deg"]) for r in rows]); y = np.array([float(r["reference_deg"]) for r in rows])
    if len(x) < 8: raise SystemExit("Need at least 8 pairs to train a calibration (got %d)." % len(x))
    o = np.argsort(x); x, y = x[o], y[o]
    before = float(np.sqrt(np.mean((x - y) ** 2)))
    span = x.max() - x.min()
    if span < 25:
        rms, r0, w, c = fit_hockey(x, y)
        lo, hi = float(np.floor(r0)), float(np.floor(r0 + w))
        knots = [0.0, lo, hi, 165.0, 180.0]
        top = min(hi + c, 179.0)
        values = [0.0, lo, hi + c, min(165.0 + c, 179.0), 180.0]
        for i in range(1, len(values)):          # keep strictly monotone
            values[i] = max(values[i], values[i - 1] + 0.01)
        loo = loocv_hockey(x, y); kind = "hockey_stick"
    else:
        f = pava(y); knots = [float(v) for v in x]; values = [float(v) for v in f]
        keep = [0]
        for i in range(1, len(knots)):
            if knots[i] > knots[keep[-1]] + 0.5: keep.append(i)
        knots = [knots[i] for i in keep]; values = [values[i] for i in keep]
        pred = np.interp(x, knots, values); rms = float(np.sqrt(np.mean((pred - y) ** 2)))
        errs = []
        for k in range(len(x)):
            m = np.arange(len(x)) != k; fk = pava(y[m]); errs.append(np.interp(x[k], x[m], fk) - y[k])
        loo = float(np.sqrt(np.mean(np.square(errs)))); kind = "isotonic"
    maxcorr = max(abs(v - k) for k, v in zip(knots, values))
    prof = {"model": "piecewise_linear_v1", "slope": 1.0, "intercept": 0.0,
            "max_correction_deg": round(maxcorr + 1.0, 2), "residual_std_deg": round(loo, 2),
            "source": "trained_" + kind, "knots": [round(k, 2) for k in knots], "values": [round(v, 2) for v in values],
            "created_at": datetime.date.today().isoformat(), "n_samples": int(len(x)),
            "rmse_before_deg": round(before, 2), "rmse_after_deg": round(rms, 2), "rmse_loocv_deg": round(loo, 2)}
    json.dump(prof, open(a.o, "w"), indent=2)
    print(f"{kind}: n={len(x)} RMS before={before:.2f}  after={rms:.2f}  leave-one-out={loo:.2f} deg -> {a.o}")
    if loo > 4.5: print("WARNING: leave-one-out RMS > 4.5 deg; the app will ignore this profile.")
    if maxcorr > 10: print("WARNING: a correction > 10 deg at some knot; the app's safety check will reject it.")

if __name__ == "__main__":
    main()
