"""Data set C: geodesics of a four-joint arm against reaches with measured angles.

    python studies/recorded_reaches/four_joints.py      # writes results_c.json

The angles are those of the exoskeleton, as its paper describes them: elevation about the front-back
axis, inward rotation about the vertical axis, flexion about the sideways axis, and the elbow (0 when
straight). Axes: right, ahead, up, from a right shoulder. The Jacobians in the file belong to other
axes, which put the same target in different places (see PROTOCOL.md); do not use them. A geodesic is found as the
path of least energy between two postures, not by shooting as in ``geodesics/reach.py``.
"""

from __future__ import annotations

import io
import json
import zipfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from geodesics.arm import Arm
from geodesics.reach import even_spacing
from movements import DATA

HERE = Path(__file__).parent
MODELS = ("geodesic", "joint line", "hand line")
UPPER, FORE = 0.357, 0.49
PEOPLE = range(17)
#: Added to flexion and elbow (degrees). Chosen so that the two conditions reach the same targets.
OFFSET = (20, 0)
OTHER_OFFSETS = {"flexion +0": (0, 0), "flexion +10": (10, 0), "flexion +30": (30, 0),
                 "elbow +20": (0, 20)}


@dataclass(frozen=True)
class Body:
    """Mass, centre of mass and inertia (about the centre) of the two segments."""

    m1: float
    a1: float
    i1: float
    m2: float
    a2: float
    i2: float
    long1: float = 0.0026
    long2: float = 0.0013
    motors: float = 0.0


def body_of(arm: Arm) -> Body:
    s = UPPER / arm.l1
    return Body(arm.m1, arm.a1 * s, arm.i1 * s**2, arm.m2, arm.a2, arm.i2)


BODY = body_of(Arm())
VARIANTS = {
    "forearm x0.5": replace(BODY, m2=BODY.m2 / 2, i2=BODY.i2 / 2),
    "forearm x2": replace(BODY, m2=BODY.m2 * 2, i2=BODY.i2 * 2),
    "upper arm x2": replace(BODY, m1=BODY.m1 * 2, i1=BODY.i1 * 2),
    "lengthwise x10": replace(BODY, long1=0.026, long2=0.013),
    "motors": replace(BODY, motors=0.1),
}


def axes(q):
    """Directions of the upper arm, the forearm, their two normals in the arm's plane, and the
    normal of that plane."""
    q1, q2, q3, q4 = np.moveaxis(np.asarray(q, float), -1, 0)
    c1, s1, c2, s2 = np.cos(q1), np.sin(q1), np.cos(q2), np.sin(q2)
    first = np.stack([s1, 0 * s1, -c1], -1)  # the hanging arm, after elevation
    second = np.stack([-s2 * c1, c2, -s2 * s1], -1)  # where flexion takes it
    normal = np.cross(first, second)

    def along(angle):
        return np.cos(angle)[..., None] * first + np.sin(angle)[..., None] * second

    return along(q3), along(q3 + q4), along(q3 + np.pi / 2), along(q3 + q4 + np.pi / 2), normal


def elbow(q):
    return UPPER * axes(q)[0]


def hand(q):
    upper, fore, *_ = axes(q)
    return UPPER * upper + FORE * fore


def features(q, body: Body):
    """A point (..., 25) whose squared speed is twice the kinetic energy of the arm."""
    upper, fore, n1, n2, normal = axes(q)
    parts = [np.sqrt(body.m1) * body.a1 * upper,
             np.sqrt(body.m2) * (UPPER * upper + body.a2 * fore)]
    for i, long, u, n in ((body.i1, body.long1, upper, n1), (body.i2, body.long2, fore, n2)):
        parts += [np.sqrt(i - long / 2) * u, np.sqrt(long / 2) * n, np.sqrt(long / 2) * normal]
    return np.concatenate(parts + [np.sqrt(body.motors) * np.asarray(q, float)], -1)


def straight(a, b, steps):
    s = np.linspace(0, 1, steps + 1)[None, :, None]
    return a[:, None] * (1 - s) + b[:, None] * s


def geodesic(a, b, body: Body, steps=40, modes=12, rounds=150):
    """Postures (n, steps + 1, 4) on the geodesic from ``a`` to ``b``; NaN if not found.

    The path is a straight line in the angles plus sine waves. The sum of the
    squared steps of ``features`` is made least with the Levenberg-Marquardt method.
    """
    if len(a) > 24:  # small groups, so that a few slow ones do not hold up the rest
        return np.concatenate([geodesic(a[i:i + 24], b[i:i + 24], body, steps, modes, rounds)
                               for i in range(0, len(a), 24)])
    base = straight(a, b, steps)
    s = np.linspace(0, 1, steps + 1)
    wave = np.sin(np.pi * np.outer(s, np.arange(1, modes + 1)))
    w = np.zeros((len(a), modes, 4))
    damping = np.full(len(a), 1e-3)
    done = np.zeros(len(a), bool)

    def path(w):
        return base + np.einsum("sk,nkj->nsj", wave, w)

    def residual(q):
        return np.diff(features(q, body), axis=1)

    q = path(w)
    r = residual(q)
    cost = (r**2).sum((1, 2))
    for _ in range(rounds):
        h = 1e-6
        slope = np.stack([(features(q + h * e, body) - features(q - h * e, body)) / (2 * h)
                          for e in np.eye(4)], -1)  # n, s, features, joints
        j = np.diff(np.einsum("nsfj,sk->nsfkj", slope, wave), axis=1)
        j = j.reshape(len(a), -1, 4 * modes)
        flat = r.reshape(len(a), -1)
        normal = np.einsum("nfi,nfj->nij", j, j)
        gradient = np.einsum("nfi,nf->ni", j, flat)
        size = np.einsum("nii->n", normal) / (4 * modes)
        step = np.linalg.solve(normal + (damping * size)[:, None, None] * np.eye(4 * modes),
                               -gradient[..., None])[..., 0]
        trial = w + step.reshape(w.shape)
        q_new = path(trial)
        r_new = residual(q_new)
        cost_new = (r_new**2).sum((1, 2))
        better = cost_new <= cost
        w[better], q[better], r[better] = trial[better], q_new[better], r_new[better]
        small = cost - cost_new <= 1e-11 * cost
        done = done | (better & small)
        cost = np.where(better, cost_new, cost)
        damping = np.clip(np.where(better, damping / 10, damping * 10), 1e-12, 1e6)
        if done.all():
            break
    q[~done] = np.nan
    return q


def movements(person: int, condition="Natural", offset=OFFSET):
    """Postures of the usable movements, trimmed, and their targets."""
    from scipy.io import loadmat

    with zipfile.ZipFile(DATA / "C.zip") as z:
        name = next(n for n in z.namelist() if n.endswith(".mat"))
        everyone = loadmat(io.BytesIO(z.read(name)), squeeze_me=True, struct_as_record=False)
    everyone = everyone["data_first_experiment"]
    out, targets, why = [], [], {}
    for c in everyone[person].conditions:
        if c.name != condition:
            continue
        for k, target in enumerate(c.targets):
            for trial in np.atleast_1d(target.trials):
                q = np.asarray(trial.q, float) + np.radians([0, 0, *offset])
                x = hand(q)
                v = np.linalg.norm(np.gradient(x, axis=0), axis=1)
                top = int(v.argmax())
                slow = np.flatnonzero(v < 0.1 * v[top])
                before, after = slow[slow < top], slow[slow > top]
                i = before[-1] + 1 if len(before) else 0
                j = after[0] - 1 if len(after) else len(q) - 1
                chord = np.linalg.norm(x[j] - x[i])
                length = np.linalg.norm(np.diff(x[i:j + 1], axis=0), axis=1).sum()
                reason = ("short" if chord < 0.10 else
                          "roundabout" if length > 1.5 * chord else None)
                if reason:
                    why[reason] = why.get(reason, 0) + 1
                    continue
                out.append(q[i:j + 1])
                targets.append(k)
    return out, np.array(targets), why


def rms(path, model):
    """RMS distance in per cent of the distance from start to end of the hand."""
    return 100 * np.sqrt(((path - model) ** 2).sum(-1).mean(-1))


def by_target(values, target):
    return float(np.mean([np.nanmean(values[target == k]) for k in np.unique(target)]))




def hand_line(x):
    s = np.linspace(0, 1, x.shape[1])[None, :, None]
    return x[:, :1] * (1 - s) + x[:, -1:] * s


def predict(a, b, body):
    """Hand path and elbow path of each model between two postures."""
    paths = {"geodesic": geodesic(a, b, body), "joint line": straight(a, b, 40)}
    out = {}
    for name, q in paths.items():
        ok = np.isfinite(q).all((1, 2))
        h = np.full((len(q), 101, 3), np.nan)
        e = h.copy()
        h[ok] = even_spacing(hand(q[ok]))
        e[ok] = even_spacing(elbow(q[ok]))
        out[name] = h, e
    out["hand line"] = hand_line(out["joint line"][0]), None
    return out


def share(x, predicted):
    """Bend of the recorded paths as a share of the predicted bend."""
    d, g = x - hand_line(x), predicted - hand_line(predicted)
    ok = np.isfinite(g).all((1, 2))
    size = np.linalg.norm(x[ok, -1] - x[ok, 0], axis=-1)[:, None, None] ** 2
    return float((d[ok] * g[ok] / size).sum() / (g[ok] ** 2 / size).sum())


def score(x, model, target):
    chord = np.linalg.norm(x[:, -1] - x[:, 0], axis=-1)
    ok = np.isfinite(model["geodesic"][0]).all((1, 2))
    out = {m: by_target((rms(x, model[m][0]) / chord)[ok], target[ok]) for m in MODELS}
    out["gain"] = share(x, model["geodesic"][0])
    return out


def score_with_offset(number, offset):
    q, target, _ = movements(number, offset=offset)
    x = np.concatenate([even_spacing(hand(p)[None]) for p in q])
    a, b = np.array([p[0] for p in q]), np.array([p[-1] for p in q])
    return score(x, predict(a, b, BODY), target)


def person(number, condition="Natural"):
    q, target, why = movements(number, condition)
    x = np.concatenate([even_spacing(hand(p)[None]) for p in q])
    e = np.concatenate([even_spacing(elbow(p)[None]) for p in q])
    a, b = np.array([p[0] for p in q]), np.array([p[-1] for p in q])
    chord = np.linalg.norm(x[:, -1] - x[:, 0], axis=-1)
    model = predict(a, b, BODY)
    found = np.isfinite(model["geodesic"][0]).all((1, 2))
    result = dict(person=number + 1, used=len(q), left_out=why, distance=float(chord.mean()),
                  not_solved=int((~found).sum()), score=score(x, model, target))
    result["elbow"] = {m: by_target((rms(e, model[m][1]) / chord)[found], target[found])
                       for m in MODELS[:2]}
    result["targets"] = [score(x[target == k], {m: (v[0][target == k], None)
                                                for m, v in model.items()}, target[target == k])
                         for k in range(3)]
    if condition == "Natural":
        for name, body in VARIANTS.items():
            other = dict(model, geodesic=predict_geodesic(a, b, body))
            result[f"score {name}"] = score(x, other, target)
        bend = (x - hand_line(x)) / chord[:, None, None]
        noise = np.empty_like(bend)
        for k in range(3):
            noise[target == k] = bend[target == k] - bend[target == k].mean(0)
        for m in MODELS:
            fake = model[m][0] + noise * chord[:, None, None]
            result[f"simulated {m}"] = score(fake[found], {n: (v[0][found], None)
                                                           for n, v in model.items()},
                                             target[found])
    return result


def predict_geodesic(a, b, body):
    q = geodesic(a, b, body)
    ok = np.isfinite(q).all((1, 2))
    h = np.full((len(q), 101, 3), np.nan)
    h[ok] = even_spacing(hand(q[ok]))
    return h, None


def main():
    from analyse import summary

    rng = np.random.default_rng(2015)
    with ProcessPoolExecutor() as pool:
        natural = pool.map(person, PEOPLE)
        viscous = pool.map(person, PEOPLE, ["Viscous"] * len(PEOPLE))
        offsets = {k: pool.map(score_with_offset, PEOPLE, [v] * len(PEOPLE))
                   for k, v in OTHER_OFFSETS.items()}
        natural, viscous = list(natural), list(viscous)
        for name, scores in offsets.items():
            for one, value in zip(natural, scores):
                one[f"score {name}"] = value
    keys = [k for k in natural[0] if k.startswith(("score", "simulated"))]
    result = {"people": natural, "viscous": viscous,
              "summary": {k: summary(natural, k, rng) for k in keys}}
    result["summary"]["viscous"] = summary(viscous, "score", rng)
    (HERE / "results_c.json").write_text(json.dumps(
        json.loads(json.dumps(result), parse_float=lambda v: float(f"{float(v):.5g}"))))
    print(json.dumps(result["summary"], indent=1))


if __name__ == "__main__":
    main()
