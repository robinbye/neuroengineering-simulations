"""Compare geodesics with recorded reaches, by the rules in PROTOCOL.md.

    python studies/recorded_reaches/analyse.py          # writes results.json
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.stats import wilcoxon

from geodesics.arm import Arm
from geodesics.reach import even_spacing, geodesic, hand_line, joint_angles, joint_line
from movements import DATA, free_reaches, object_reaches

HERE = Path(__file__).parent
MODELS = ("geodesic", "joint line", "hand line")
PIXELS_PER_METRE = (127.9 + 215.3) / (0.087 + 0.156)
#: Human arm with the marker on the index finger, wrist still.
HUMAN = Arm(l2=0.43)
#: The virtual object of data set B (Table 1 of the 2016 paper).
PENDULUM = Arm(l1=0.2, l2=0.2, m1=10, m2=10, a1=0.1, a2=0.1, i1=0.4, i2=0.4)
DISTANCES = np.arange(0.30, 0.601, 0.05)  # shoulder to the middle of the workspace, m
BEARINGS = np.radians(np.arange(60, 151, 10))  # 90 is straight ahead of the shoulder
SIZES = (0.9, 1.0, 1.1)
PEOPLE_A = range(1, 21)
PEOPLE_B = [(g, p) for g in (1, 2, 3) for p in range(1, 9)]


def resized(arm: Arm, size: float) -> Arm:
    return replace(arm, l1=arm.l1 * size, l2=arm.l2 * size, a1=arm.a1 * size,
                   a2=arm.a2 * size, i1=arm.i1 * size**2, i2=arm.i2 * size**2)


def heavier_forearm(arm: Arm, factor: float) -> Arm:
    return replace(arm, m2=arm.m2 * factor, i2=arm.i2 * factor)


def predict(model: str, arm: Arm, start, end, steps: int = 24) -> np.ndarray:
    """Hand paths (n, 101, 2) from ``start`` to ``end``, relative to the shoulder."""
    if model == "hand line":
        return hand_line(start, end)
    a, b = joint_angles(arm, start), joint_angles(arm, end)
    q = geodesic(arm, a, b, steps) if model == "geodesic" else joint_line(a, b, steps)
    return even_spacing(arm.hand(q))


def error(path, model) -> np.ndarray:
    """RMS distance in per cent of the distance from start to end."""
    chord = np.linalg.norm(path[:, -1] - path[:, 0], axis=-1)
    return 100 * np.sqrt(((path - model) ** 2).sum(-1).mean(-1)) / chord


def sideways(path) -> np.ndarray:
    """Deviation from the hand line, to the left, as a share of its length."""
    chord = path[:, -1] - path[:, 0]
    length = np.linalg.norm(chord, axis=-1)[:, None]
    r = path - path[:, :1]
    return (chord[:, None, 0] * r[..., 1] - chord[:, None, 1] * r[..., 0]) / length**2


def by_condition(values, condition) -> float:
    return float(np.mean([np.nanmean(values[condition == c]) for c in np.unique(condition)]))


def mean_paths(path, condition):
    return np.array([path[condition == c].mean(0) for c in np.unique(condition)])


def gain(path, predicted) -> float:
    d, g = sideways(path), sideways(predicted)
    ok = np.isfinite(g).all(-1)
    return float((d[ok] * g[ok]).sum() / (g[ok] ** 2).sum())


# ---------------------------------------------------------------- free reaches


def setups():
    return [(d, b, s) for d in DISTANCES for b in BEARINGS for s in SIZES]


def middle(setup):
    """Middle of the workspace seen from the shoulder."""
    return setup[0] * np.array([np.cos(setup[1]), np.sin(setup[1])])


def conditions(m):
    return np.array([f"{d}{o}{r}{p}" for d, o, r, p in
                     zip(m["direction"], m["out"], m["distance"], m["pace"])])


def metres(m):
    centre = np.median(m["path"][m["out"]][:, 0], axis=0)
    return (m["path"] - centre) / PIXELS_PER_METRE


def errors_over_setups(model, path, human):
    """Error of each path (rows) for each possible position of the shoulder."""
    out = []
    for s in setups():
        p = path + middle(s)
        if np.linalg.norm(p, axis=-1).max() > s[2] * (human.l1 + human.l2) - 0.02:
            out.append(np.full(len(p), np.nan))  # the arm would have to be stretched out
            continue
        out.append(error(p, predict(model, resized(human, s[2]), p[:, 0], p[:, -1], 12)))
    return np.array(out).T


def score_free(path, condition, human=HUMAN):
    """Choose the shoulder on the odd movements, score on the even ones."""
    odd, even = slice(1, None, 2), slice(0, None, 2)
    train = mean_paths(path[odd], condition[odd])
    test = mean_paths(path[even], condition[even])
    result = {}
    for model in MODELS:
        if model == "hand line":
            best = (0.45, np.pi / 2, 1.0)
        else:
            e = errors_over_setups(model, train, human).mean(0)
            best = setups()[int(np.nanargmin(e))]
        arm = resized(human, best[2])
        single, average = path[even] + middle(best), test + middle(best)
        on_single = predict(model, arm, single[:, 0], single[:, -1])
        result[model] = dict(
            error=by_condition(error(single, on_single), condition[even]),
            error_average=float(error(average, predict(
                model, arm, average[:, 0], average[:, -1])).mean()),
            distance=best[0], bearing=float(np.degrees(best[1])), size=best[2])
        if model == "geodesic":
            result["gain"] = gain(single, on_single)
    # The best any model of the path could do: the average path of the other half.
    result["ceiling"] = float(np.mean([
        np.sqrt(((sideways(path[even][condition[even] == c]) - sideways(t[None])) ** 2)
                .mean(-1)).mean() for c, t in zip(np.unique(condition), train)]) * 100)
    return result


def same_path_tests(path, condition_of, a_is, rng):
    """Difference between the average paths of two kinds of the same movement.

    Compared with the difference that is left when the kinds are shuffled.
    """
    def difference(mask):
        out = []
        for c in np.unique(condition_of):
            i = condition_of == c
            x, y = path[i & mask], path[i & ~mask]
            out.append(np.sqrt(((x.mean(0) - y.mean(0)) ** 2).mean()))
        return 100 * float(np.mean(out))

    shuffled = []
    for _ in range(100):
        mask = a_is.copy()
        for c in np.unique(condition_of):
            i = np.flatnonzero(condition_of == c)
            mask[i] = rng.permutation(mask[i])
        shuffled.append(difference(mask))
    return dict(observed=difference(a_is), chance=float(np.mean(shuffled)))


def person_free(person):
    m, seen, why = free_reaches(person)
    rng = np.random.default_rng(person)
    path, condition = metres(m), conditions(m)
    result = dict(person=person, seen=seen, used=len(path), left_out=why)
    result["score"] = score_free(path, condition)
    for factor in (0.5, 2.0):
        result[f"score forearm x{factor}"] = score_free(
            path, condition, heavier_forearm(HUMAN, factor))
    # Added after the first results: a mirrored recording should follow the arm less.
    result["score mirrored"] = score_free(path * [-1, 1], condition)
    # The whole range of shoulder positions, nothing chosen.
    average = mean_paths(path, condition)
    straight = error(average, hand_line(average[:, 0], average[:, -1])).mean()
    result["map"] = {}
    for model in MODELS[:2]:
        e = errors_over_setups(model, average, HUMAN).mean(0)
        result["map"][model] = (e - straight).tolist()
    gains = []
    for s in setups():
        p = average + middle(s)
        gains.append(gain(p, predict("geodesic", resized(HUMAN, s[2]), p[:, 0], p[:, -1], 12)))
    result["map"]["gain"] = gains
    # Same line travelled out and back: "right, out" and "left, back".
    d, out = m["direction"], m["out"]
    opposite = {"right": "left", "left": "right", "up": "down", "down": "up"}
    arm = np.where(out, d, [opposite[x] for x in d])
    line = sideways(path)
    line[~out] = -line[~out][:, ::-1]
    group = np.array([f"{a}{r}{p}" for a, r, p in zip(arm, m["distance"], m["pace"])])
    result["out and back"] = same_path_tests(line, group, out, rng)
    group = np.array([f"{a}{r}{o}" for a, r, o in zip(arm, m["distance"], out)])
    result["slow and fast"] = same_path_tests(line, group, m["pace"] == "fast", rng)
    # Simulated people who follow a model exactly, with the real noise.
    noise = path.copy()
    for c in np.unique(condition):
        i = condition == c
        p = path[i]
        chord = p[:, -1] - p[:, 0]
        length = np.linalg.norm(chord, axis=-1)[:, None, None]
        normal = np.stack([-chord[:, 1], chord[:, 0]], -1)[:, None] / length
        s = sideways(p)
        noise[i] = (s - s.mean(0))[..., None] * normal * length
    allowed = [s for s in setups() if 0.35 <= s[0] <= 0.5 and 80 < np.degrees(s[1]) < 135]
    truth = allowed[rng.integers(len(allowed))]
    p = path + middle(truth)
    for model in MODELS:
        fake = predict(model, resized(HUMAN, truth[2]), p[:, 0], p[:, -1]) + noise
        ok = np.isfinite(fake).all((1, 2))
        result[f"simulated {model}"] = score_free(fake[ok] - middle(truth), condition[ok])
    # Timing.
    result["timing"] = timing(m["progress"], predict_progress(path))
    return result


def minimum_jerk(samples=101):
    """Progress between the moments where the speed passes 10 % of its peak."""
    t = np.linspace(0, 1, 100001)
    s = 10 * t**3 - 15 * t**4 + 6 * t**5
    v = 30 * t**2 - 60 * t**3 + 30 * t**4
    i = np.flatnonzero(v >= 0.1 * v.max())
    s, t = s[i[0]:i[-1] + 1], t[i[0]:i[-1] + 1]
    return np.interp(np.linspace(t[0], t[-1], samples), t, (s - s[0]) / (s[-1] - s[0]))


def predict_progress(path, arm=HUMAN, offset=(0.45, np.pi / 2)):
    """Progress of the hand along a geodesic at constant kinetic energy."""
    p = path + offset[0] * np.array([np.cos(offset[1]), np.sin(offset[1])])
    a, b = joint_angles(arm, p[:, 0]), joint_angles(arm, p[:, -1])
    return hand_progress(arm.hand(geodesic(arm, a, b, 100)))


def hand_progress(xy):
    s = np.cumsum(np.linalg.norm(np.diff(xy, axis=1), axis=-1), axis=1)
    return np.concatenate([np.zeros((len(s), 1)), s / s[:, -1:]], 1)


def timing(progress, unforced):
    def rms(model):
        return float(100 * np.nanmean(np.sqrt(((progress - model) ** 2).mean(-1))))
    return {"minimum jerk": rms(minimum_jerk()), "constant energy": rms(unforced)}


# ------------------------------------------------------------- virtual object


class PendulumAndArm:
    """The pendulum held by a human arm: the two inertias add up at the hand."""

    def __init__(self, shoulder):
        self.shoulder = np.asarray(shoulder, float)

    def metric(self, xy):
        """2 x 2 inertia felt at the hand, for positions (n, 2)."""
        total = np.zeros((len(xy), 2, 2))
        # The person sits opposite the pendulum, so their frame is turned by half a turn.
        for arm, r in ((PENDULUM, xy), (HAND_ON_HANDLE, self.shoulder - xy)):
            q = joint_angles(arm, r)
            i1, i3, i5 = arm.inertia_constants
            c = np.cos(q[:, 1])
            m = np.empty((len(q), 2, 2))
            m[:, 0, 0], m[:, 1, 1] = i1 + i3 + 2 * i5 * c, i3
            m[:, 0, 1] = m[:, 1, 0] = i3 + i5 * c
            j = np.moveaxis(arm.jacobian(q.T), -1, 0)
            inv = np.linalg.inv(j)
            total = total + np.swapaxes(inv, 1, 2) @ m @ inv
        return total

    def path(self, a, b, points=61):
        """Shortest path in this metric, as a straight line plus six sine waves."""
        s = np.linspace(0, 1, points)[:, None]
        base = a * (1 - s) + b * s
        modes = np.sin(np.pi * np.arange(1, 7) * s)  # six sine waves per axis

        def energy(w):
            p = base + modes @ w.reshape(6, 2)
            d, mid = np.diff(p, axis=0), (p[1:] + p[:-1]) / 2
            e = np.einsum("ni,nij,nj->", d, self.metric(mid), d)
            return e if np.isfinite(e) else 1e9

        w = minimize(energy, np.zeros(12), method="BFGS", options=dict(maxiter=300)).x
        return base + modes @ w.reshape(6, 2)


#: The hand holds a handle, so the arm of the 2015 paper as it is.
HAND_ON_HANDLE = Arm()
PAIRS = [(a, b) for a in range(3) for b in range(3) if a != b]
TARGETS = np.array([[-0.15, 0.17], [0.0, 0.37], [0.20, 0.17]])


def scores_object(path, condition, block, late):
    out = {}
    for model in MODELS:
        e = error(path, predict(model, PENDULUM, path[:, 0], path[:, -1], 60))
        out[model] = by_condition(e[late], condition[late])
        out[model + " blocks"] = [by_condition(e[block == k], condition[block == k])
                                  for k in range(1, 11)]
    g = predict("geodesic", PENDULUM, path[:, 0], path[:, -1], 60)
    out["gain"] = gain(path[late], g[late])
    out["gain blocks"] = [gain(path[block == k], g[block == k]) for k in range(1, 11)]
    out["gain pairs"] = [gain(path[late & (condition == k)], g[late & (condition == k)])
                         for k in range(6)]
    out["not solved"] = int(np.isnan(g).any((1, 2)).sum())
    return out


def person_object(key):
    m, seen, why = object_reaches(*key)
    rng = np.random.default_rng(100 * key[0] + key[1])
    path, block = m["path"], m["block"]
    # Overshoot can carry a hand out of the pendulum's reach; those ends cannot be modelled.
    inside = np.linalg.norm(path[:, [0, -1]], axis=-1).max(-1) < 0.395
    if not inside.all():
        why["end out of the object's reach"] = int((~inside).sum())
    m = {k: v[inside] for k, v in m.items()}
    path, block = path[inside], block[inside]
    condition = np.array([PAIRS.index((a, b)) for a, b in zip(m["a"], m["b"])])
    late = block >= 6
    result = dict(group=key[0], person=key[1], seen=seen, used=len(path), left_out=why,
                  score=scores_object(path, condition, block, late))
    noise = path.copy()
    for c in range(6):
        i = condition == c
        noise[i] = path[i] - path[i].mean(0)
        s = np.linspace(0, 1, 101)[:, None]
        noise[i] -= noise[i][:, :1] * (1 - s) + noise[i][:, -1:] * s  # keep the ends
    for model in MODELS:
        fake = predict(model, PENDULUM, path[:, 0], path[:, -1], 60) + noise
        result[f"simulated {model}"] = scores_object(fake, condition, block, late)
    way = m["a"] < m["b"]
    line = sideways(path)
    line[~way] = -line[~way][:, ::-1]
    pair = m["a"] + m["b"]
    result["out and back"] = same_path_tests(line[late], pair[late], way[late], rng)
    q = joint_angles(PENDULUM, path[:, 0]), joint_angles(PENDULUM, path[:, -1])
    unforced = hand_progress(PENDULUM.hand(geodesic(PENDULUM, *q, 100)))
    result["timing"] = timing(m["progress"][late], unforced[late])
    result["average"] = [path[late & (condition == k)].mean(0).tolist() for k in range(6)]
    return result


def arm_added(average_paths):
    """Gain in group 1 and 2 if the inertia of a human arm is added to the object."""
    out = []
    for x in (-0.25, -0.10, 0.05):
        for y in (0.60, 0.70):
            farthest = np.linalg.norm(TARGETS - (x, y), axis=1).max()
            if farthest > HAND_ON_HANDLE.l1 + HAND_ON_HANDLE.l2 - 0.02:
                continue  # this shoulder cannot reach all targets
            both = PendulumAndArm((x, y))
            ideal = even_spacing([both.path(TARGETS[a], TARGETS[b]) for a, b in PAIRS])
            alone = predict("geodesic", PENDULUM, *(TARGETS[[p[i] for p in PAIRS]]
                                                    for i in (0, 1)), 60)
            out.append(dict(shoulder=[x, y], ratio=gain(ideal, alone),
                            gain=[gain(np.array(p), ideal) for p in average_paths]))
    return out


# --------------------------------------------------------------------- summary


def compare(a, b, rng):
    d = np.asarray(a) - np.asarray(b)
    boot = d[rng.integers(len(d), size=(10_000, len(d)))].mean(1)
    return dict(difference=float(d.mean()), low=float(np.quantile(boot, 0.025)),
                high=float(np.quantile(boot, 0.975)), p=float(wilcoxon(d).pvalue),
                people=int((d < 0).sum()), n=len(d))


def average(values, rng):
    return {k: v for k, v in compare(values, np.zeros(len(values)), rng).items()
            if k not in ("p", "people")}


def summary(people, key, rng):
    s = [p[key] for p in people]
    out = {m: float(np.mean([v[m]["error"] if isinstance(v[m], dict) else v[m] for v in s]))
           for m in MODELS}
    get = {m: [v[m]["error"] if isinstance(v[m], dict) else v[m] for v in s] for m in MODELS}
    for other in MODELS[1:]:
        out[f"geodesic minus {other}"] = compare(get["geodesic"], get[other], rng)
    out["joint line minus hand line"] = compare(get["joint line"], get["hand line"], rng)
    out["gain"] = average([v["gain"] for v in s], rng)
    return out


def main():
    rng = np.random.default_rng(2015)
    with ProcessPoolExecutor() as pool:
        obj = pool.map(person_object, PEOPLE_B)
        have_free = (DATA / "A").exists()
        free = list(pool.map(person_free, PEOPLE_A)) if have_free else []
        obj = list(obj)
    keys = ["score"] + [f"simulated {m}" for m in MODELS]
    result = {"people": {"free": free, "object": obj}, "summary": {}}
    for g in (1, 2, 3):
        group = [p for p in obj if p["group"] == g]
        result["summary"][f"object group {g}"] = {k: summary(group, k, rng) for k in keys}
    if free:
        keys += ["score forearm x0.5", "score forearm x2.0", "score mirrored"]
        result["summary"]["free"] = {k: summary(free, k, rng) for k in keys}
    result["arm added"] = arm_added(
        [np.mean([p["average"] for p in obj if p["group"] == g], axis=0) for g in (1, 2)])
    (HERE / "results.json").write_text(json.dumps(
        json.loads(json.dumps(result), parse_float=lambda v: float(f"{float(v):.5g}"))))
    print(json.dumps(result["summary"], indent=1))


if __name__ == "__main__":
    main()
