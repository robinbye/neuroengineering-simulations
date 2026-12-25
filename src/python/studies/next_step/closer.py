"""Looked at after the result of ``predict.py`` was known, so a hint and not a test.

The geodesic and the straight hand path predict about equally well, and they bend the same way. Here the
recorded bend is split between the two, for elbow and wrist together and for each alone. The same is done for
made-up movements that follow one of them.
"""

from __future__ import annotations

import json
from multiprocessing import Pool

import numpy as np
from scipy.spatial.transform import Rotation

from models import arm_of, continued, nearest, places, posture
from predict import HERE, NOISE, SCALE, interval, load, triples

PAIR = "geodesic", "straight hand"
PARTS = {"both": slice(0, 6), "elbow": slice(0, 3), "wrist": slice(3, 6)}


def split(points, frames, lengths):
    arm, frame = arm_of(lengths), Rotation.from_quat(frames)
    a, b, c = [posture(points[:, i, :3], points[:, i, 3:]) for i in range(3)]
    goal, start = places(*c, lengths), places(*b, lengths)
    paths = {m: continued(m, arm, lengths, a, b, frame, SCALE) for m in (*PAIR, "constant turning")}
    out = {}
    for name, part in PARTS.items():
        _, s, d = nearest(paths["constant turning"][..., part], SCALE, goal[:, part])
        n = np.arange(len(s))
        i = np.clip(np.searchsorted(SCALE, s) - 1, 0, len(SCALE) - 2)
        w = ((s - SCALE[i]) / np.diff(SCALE)[i])[:, None]
        here = {m: ((1 - w) * p[i, n] + w * p[i + 1, n])[:, part] for m, p in paths.items()}
        across = lambda x: x - (x * d).sum(-1, keepdims=True) * d  # noqa: E731
        base = here["constant turning"]
        bends = np.stack([across(here[m] - base).ravel() for m in PAIR], 1)
        shares = np.linalg.lstsq(bends, across(goal[:, part] - base).ravel(), rcond=None)[0]
        moved = np.sqrt(((goal - start)[:, part] ** 2).sum(-1).mean())
        for m, share in zip(PAIR, shares):
            gap = nearest(paths[m][..., part], SCALE, goal[:, part])[0]
            out[f"{name}: share of {m}"] = float(share)
            out[f"{name}: error % of {m}"] = float(100 * np.sqrt((gap**2).mean()) / moved)
    return out


def one(number):
    lengths, movements = load(number)
    points, frames, _ = triples(movements)
    out = {"recordings": split(points, frames, lengths)}
    a, b = [posture(points[:, i, :3], points[:, i, 3:]) for i in (0, 1)]
    rng = np.random.default_rng(number)
    moved = np.linalg.norm(np.diff(points, axis=1), axis=-1)
    i = np.argmin(np.abs(SCALE[:, None] - 1 - np.clip(moved[:, 1] / moved[:, 0], 0, 2.9)), axis=0)
    for m in PAIR:
        new = points.copy()
        new[:, 2] = continued(m, arm_of(lengths), lengths, a, b, Rotation.from_quat(frames), SCALE)[i, np.arange(len(i))]
        out[f"made up: {m}"] = split(new + rng.normal(0, NOISE, new.shape), frames, lengths)
    return out


if __name__ == "__main__":
    with Pool(4) as pool:
        done = pool.map(one, range(1, 21), chunksize=1)
    result = {k: {q: interval(np.array([d[k][q] for d in done])) for q in done[0][k]} for k in done[0]}
    (HERE / "closer.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1).replace("[\n   ", "[").replace(",\n   ", ",").replace("\n  ]", "]"))
