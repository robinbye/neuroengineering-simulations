"""Question 1 of PROTOCOL.md: does one step's geodesic predict the next step?

    python predict.py            the recordings
    python predict.py made-up    movements that follow each model in turn
"""

from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.stats import wilcoxon

from models import MODELS, arm_of, continued, nearest, places, posture

HERE = Path(__file__).parent
SCALE = np.linspace(1, 4, 61)
NOISE = 0.001  # metres
VARIANTS = {
    "main": {}, "50 ms": {"step": 5}, "150 ms": {"step": 15}, "200 ms": {"step": 20},
    "first half": {"half": 0}, "second half": {"half": 1},
    "forearm 75 %": {"forearm": 0.75}, "forearm 125 %": {"forearm": 1.25},
    "other joint angles": {"order": "YXY"}, "trunk as frame": {"trunk": True},
}


def even(movement):
    """Shoulder, elbow, wrist and trunk of a movement at 100 samples per second, right-handed."""
    t = movement[:, 0] - movement[0, 0]
    grid = np.arange(0, t[-1], 0.01)
    at = np.column_stack([np.interp(grid, t, c) for c in movement[:, 1:10].T])
    at[:, ::3] *= -1
    trunk = movement[np.searchsorted(t, grid), 10:] * [-1, 1, 1, -1]
    return at.reshape(-1, 3, 3), Rotation.from_quat(trunk)


def triples(movements, step=10, half=None, trunk=False):
    """Elbow and wrist, seen from the shoulder, at A, B and C of every usable window."""
    points, frames, owner = [], [], []
    for number, movement in enumerate(movements):
        at, body = even(movement)
        seen = at[:, 1:] - at[:, :1]
        if trunk:
            seen = np.stack([body.inv().apply(seen[:, i]) for i in (0, 1)], 1)
        n = len(seen)
        starts = np.arange(0, n - 2 * step, step)
        # The wrist's way, to split it into halves
        path = np.r_[0, np.cumsum(np.linalg.norm(np.diff(seen[:, 1], axis=0), axis=-1))]
        if half is not None:
            starts = starts[(path[starts + step] > path[-1] / 2) == bool(half)]
        for s in starts:
            points.append(seen[[s, s + step, s + 2 * step]].reshape(3, 6))
            frames.append([0, 0, 0, 1.0] if trunk else body[int(s)].as_quat())
            owner.append(number)
    points = np.array(points)
    moved = np.linalg.norm(np.diff(points, axis=1), axis=-1)
    # Elbow angle in degrees at A, B and C
    bend = np.degrees([posture(points[:, i, :3], points[:, i, 3:])[1] for i in range(3)]).T
    good = (moved > 0.003 * step).all(1) & (bend > 15).all(1) & (bend < 165).all(1)
    return points[good], np.array(frames)[good], np.array(owner)[good]


def score(points, frames, lengths, forearm=1.0, order="XZY"):
    """Errors of the models in per cent, and the share of each model's bend that the recording has."""
    arm, frame = arm_of(lengths, forearm), Rotation.from_quat(frames)
    a, b, c = [posture(points[:, i, :3], points[:, i, 3:]) for i in range(3)]
    start, goal = places(*b, lengths), places(*c, lengths)
    paths = {m: continued(m, arm, lengths, a, b, frame, SCALE, order) for m in MODELS}
    ok = np.all([np.isfinite(p).all((0, 2)) for p in paths.values()], 0)
    travelled = np.linalg.norm(goal - start, axis=-1)[ok]
    gap, scale, along = {}, {}, {}
    for m, p in paths.items():
        gap[m], scale[m], along[m] = nearest(p[:, ok], SCALE, goal[ok])
    result = {"windows": int(ok.sum()), "left out": int((~ok).sum())}
    result["error"] = {m: float(100 * np.sqrt((g**2).mean() / (travelled**2).mean())) for m, g in gap.items()}
    result["median error"] = {m: float(100 * np.median(g / travelled)) for m, g in gap.items()}
    # Compare the models where constant turning comes closest, across its direction there
    s, d, n = scale["constant turning"], along["constant turning"], np.arange(ok.sum())
    i = np.clip(np.searchsorted(SCALE, s) - 1, 0, len(SCALE) - 2)
    part = ((s - SCALE[i]) / np.diff(SCALE)[i])[:, None]
    here = {m: (1 - part) * p[:, ok][i, n] + part * p[:, ok][i + 1, n] for m, p in paths.items()}
    across = lambda x: x - (x * d).sum(-1, keepdims=True) * d  # noqa: E731
    seen = across(goal[ok] - here["constant turning"])
    result["share of bend"], result["bend"] = {}, {}
    for m in MODELS:
        if m != "constant turning":
            bend = across(here[m] - here["constant turning"])
            result["share of bend"][m] = float((seen * bend).sum() / (bend**2).sum())
            result["bend"][m] = float(100 * np.sqrt((bend**2).sum(-1).mean() / (travelled**2).mean()))
    return result


def load(number):
    with np.load(HERE / "data" / f"s{number}.npz") as f:
        return f["lengths"], [f[k] for k in f.files if k != "lengths"]


def one(job):
    number, name = job
    lengths, movements = load(number)
    options = dict(VARIANTS[name])
    cut = {k: options.pop(k) for k in ("step", "half", "trunk") if k in options}
    points, frames, _ = triples(movements, **cut)
    return name, number, score(points, frames, lengths, **options)


def made_up(number):
    """C replaced by a place on each model's own path, and noise on all three."""
    lengths, movements = load(number)
    points, frames, _ = triples(movements)
    rng = np.random.default_rng(number)
    a, b = [posture(points[:, i, :3], points[:, i, 3:]) for i in (0, 1)]
    ratio = np.linalg.norm(points[:, 2] - points[:, 1], axis=-1) / np.linalg.norm(points[:, 1] - points[:, 0], axis=-1)
    out = {}
    for m in MODELS:
        path = continued(m, arm_of(lengths), lengths, a, b, Rotation.from_quat(frames), SCALE)
        i = np.argmin(np.abs(SCALE[:, None] - 1 - np.clip(ratio, 0, 2.9)), axis=0)
        new = points.copy()
        new[:, 2] = path[i, np.arange(len(i))]
        keep = np.isfinite(new).all((1, 2))
        new = new[keep] + rng.normal(0, NOISE, new[keep].shape)
        out[m] = score(new, frames[keep], lengths)
    return out


def interval(x):
    rng = np.random.default_rng(1)
    draws = rng.choice(x, (10000, len(x))).mean(1)
    return [round(float(v), 3) for v in (np.mean(x), *np.percentile(draws, [2.5, 97.5]))]


def summary(people):
    get = lambda kind, m: np.array([p[kind][m] for p in people])  # noqa: E731
    base = get("error", "geodesic")
    return {
        "people": len(people), "windows": sum(p["windows"] for p in people),
        "left out": sum(p["left out"] for p in people),
        "error %": {m: interval(get("error", m)) for m in MODELS},
        "median error %": {m: interval(get("median error", m)) for m in MODELS},
        "geodesic minus": {m: {"interval": interval(base - get("error", m)),
                               "people with lower error": int((base < get("error", m)).sum()),
                               "wilcoxon p": float(wilcoxon(base, get("error", m)).pvalue)}
                           for m in MODELS if m != "geodesic"},
        "share of bend": {m: interval(get("share of bend", m)) for m in people[0]["share of bend"]},
        "size of bend %": {m: interval(get("bend", m)) for m in people[0]["bend"]},
    }


if __name__ == "__main__":
    numbers = sorted(int(f.stem[1:]) for f in (HERE / "data").glob("s*.npz"))
    with Pool(4) as pool:
        if "made-up" in sys.argv:
            done = pool.map(made_up, numbers)
            result, name = {m: summary([d[m] for d in done]) for m in MODELS}, "made_up.json"
        else:
            done = pool.map(one, [(n, v) for v in VARIANTS for n in numbers], chunksize=1)
            result = {v: summary([r for w, _, r in done if w == v]) for v in VARIANTS}
            result["main"]["each person"] = {n: r for w, n, r in done if w == "main"}
            name = "prediction.json"
    (HERE / name).write_text(json.dumps(result, indent=1) + "\n")
    for v, r in result.items():
        print(v, r["people"], r["windows"], r["left out"])
        for k in ("error %", "median error %", "geodesic minus", "share of bend", "size of bend %"):
            print("  ", k, json.dumps(r[k]))
