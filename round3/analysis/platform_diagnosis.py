#!/usr/bin/env python3
"""Where do Windows and Linux runs start to differ? (R2-Maj-22). Development trace only.

Every quantity between the seed and the forecast is computed on each platform and stored; `compare` finds the first layer that differs.
  python platform_diagnosis.py dump <seed> <own.npz> [--other=<dump of the other platform>]
  python platform_diagnosis.py compare <windows.npz> <linux.npz> <out.csv>
With --other, the models are also trained on the other platform's features and targets: if the trees then agree, the training itself is reproducible and
the difference enters through its inputs."""
import csv
import platform
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prism_r3  # noqa: E402,F401  (puts the published package on the path)
from prism_repro.features import FeatureBuilder  # noqa: E402
from prism_repro.forecast import GBM_PARAMS, TAUS  # noqa: E402
from prism_repro.workload import WorkloadParams, generate_trace  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402

TRAIN = (0, 11 * 1440)
FIELDS = ("feature_idx", "num_threshold", "bin_threshold", "left", "right", "is_leaf", "count", "gain", "value")


def fit(X, y, pre, out):
    for tau in TAUS:
        m = HistGradientBoostingRegressor(loss="quantile", quantile=tau, **GBM_PARAMS).fit(X, y)
        th = m._bin_mapper.bin_thresholds_
        out[f"{pre}thresholds|{tau}"] = np.concatenate(th)
        out[f"{pre}baseline|{tau}"] = np.ravel(m._baseline_prediction)
        nodes = [p[0].nodes for p in m._predictors]
        out[f"{pre}tree_sizes|{tau}"] = np.array([len(n) for n in nodes])
        for f in FIELDS:
            out[f"{pre}{f}|{tau}"] = np.concatenate([n[f] for n in nodes])
        yield tau, m


def dump(seed, path, other=None):
    p, n = WorkloadParams(), 28 * 1440
    hour = (np.arange(n) % 1440) / 60.0
    x = np.random.default_rng([seed, 1]).standard_normal(n)
    o = {"platform": np.array(platform.platform()), "numpy": np.array(np.__version__),
         "random|normal": x, "random|gamma": np.random.default_rng([seed, 1]).gamma(40.0, 1 / 40.0, n),
         "elementary|cos": np.cos(2 * np.pi * (hour - p.h1_peak_hour) / 24), "elementary|sin": np.sin(2 * np.pi * hour / 24), "elementary|exp": np.exp(0.08 * x), "elementary|log": np.log1p(np.abs(x))}
    tr = generate_trace(seed, "stationary")
    o["counts"] = tr["counts"]
    fb = FeatureBuilder(tr["counts"], np.array(sorted(m for m, _ in p.spike_minutes)))
    ts = np.arange(max(TRAIN[0], fb.min_t), TRAIN[1] - fb.h_hi)
    X, lev = fb.matrix(ts)
    y = fb.target(ts) / lev
    o.update({"features": X, "level": lev, "target": y})
    te = np.arange(21 * 1440 - 1, 28 * 1440 - 7, 5)
    Xe, le = fb.matrix(te)
    o["test_features"] = Xe
    for tau, m in fit(X, y, "own|", o):
        o[f"own|prediction|{tau}"] = m.predict(Xe) * le
    if other:
        z = np.load(other)
        for tau, m in fit(z["features"], z["target"], "swap|", o):
            o[f"swap|prediction|{tau}"] = m.predict(z["test_features"]) * le
    np.savez_compressed(path, **o)


def row(layer, a, b):
    same = a.shape == b.shape and bool(np.array_equal(a, b, equal_nan=a.dtype.kind == "f"))
    d = dict(layer=layer, values=a.size, identical=same, values_that_differ="", largest_relative_difference="")
    if not same and a.shape == b.shape:
        x, w = a.astype(float), b.astype(float)
        bad = ~((x == w) | (np.isnan(x) & np.isnan(w)))
        d.update(values_that_differ=int(bad.sum()), largest_relative_difference=float(np.nanmax(np.abs(x - w)[bad] / np.maximum(np.abs(x[bad]), 1e-300))))
    elif not same:
        d["values_that_differ"] = f"shapes {a.shape} and {b.shape}"
    return d


def first_tree(z, w, pa, pb, tau):
    """First boosting round whose tree differs, and which node field differs there."""
    sa, sb = z[f"{pa}tree_sizes|{tau}"], w[f"{pb}tree_sizes|{tau}"]
    ea, eb = np.concatenate([[0], np.cumsum(sa)]), np.concatenate([[0], np.cumsum(sb)])
    A, B = {f: z[f"{pa}{f}|{tau}"] for f in FIELDS}, {f: w[f"{pb}{f}|{tau}"] for f in FIELDS}
    for i in range(len(sa)):
        if sa[i] != sb[i]:
            return i + 1, "structure"
        bad = [f for f in FIELDS if not np.array_equal(A[f][ea[i]:ea[i + 1]], B[f][eb[i]:eb[i + 1]], equal_nan=True)]
        if bad:
            return i + 1, "+".join(bad)
    return None, "identical"


def compare(a, b, out):
    z, w = np.load(a), np.load(b)
    print(str(z["platform"]), "|", str(w["platform"]))
    R = [row(k, z[k], w[k]) for k in ("random|normal", "random|gamma", "elementary|cos", "elementary|sin", "elementary|exp", "elementary|log", "counts", "features", "level", "target")]
    X, W = z["features"], w["features"]
    for j in range(X.shape[1]):
        if not np.array_equal(X[:, j], W[:, j], equal_nan=True):
            R.append(row(f"features, column {j}", X[:, j], W[:, j]))
    for pa, pb, name in (("own|", "own|", "each platform's own features"),) + ((("own|", "swap|", "both trained on the Windows features"),) if "swap|baseline|0.5" in w.files else ()):
        for tau in TAUS:
            R.append(row(f"bin thresholds q{tau}, {name}", z[f"{pa}thresholds|{tau}"], w[f"{pb}thresholds|{tau}"]))
            i, f = first_tree(z, w, pa, pb, tau)
            R.append(dict(layer=f"trees q{tau}, {name}", values=200, identical=i is None, values_that_differ="" if i is None else f"first differing tree: {i} ({f})", largest_relative_difference=""))
            R.append(row(f"test-week forecasts q{tau}, {name}", z[f"{pa}prediction|{tau}"], w[f"{pb}prediction|{tau}"]))
    with open(out, "w", newline="", encoding="utf-8") as g:
        c = csv.DictWriter(g, list(R[0]), lineterminator="\n")
        c.writeheader()
        c.writerows(R)
    for r in R:
        print(r)


if __name__ == "__main__":
    o = dict(x[2:].split("=", 1) for x in sys.argv if x.startswith("--"))
    dump(int(sys.argv[2]), sys.argv[3], o.get("other")) if sys.argv[1] == "dump" else compare(*sys.argv[2:5])
