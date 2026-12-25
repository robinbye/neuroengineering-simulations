"""Question 2 of PROTOCOL.md: can these recordings show that a new plan starts every 100 ms?

Tries the measure on made-up movements, with and without the smoothing that slow muscles would add.
"""

from __future__ import annotations

import json
from multiprocessing import Pool

import numpy as np
from scipy.signal import lfilter, savgol_filter

from predict import HERE, interval, load

RATE = 90  # the trackers' own samples: an even grid of 100 per second would beat with them every 100 ms
LAGS = np.arange(0, 25)  # samples
WINDOW = 11  # samples in the smoothing
NOISE = 0.00004  # metres, as measured in the recordings while the arm was still


def planned(rng, error, regular=True, muscle=0.0, distance=0.4, total=1.2):
    """A hand movement planned anew by least squared acceleration, with a seen target that is a bit off.

    ``muscle`` smooths it as slow muscles would: two equal low-pass stages with this time constant (s).
    """
    fine, x, v = 0.001, np.zeros(3), np.zeros(3)
    target = rng.normal(size=3)
    target *= distance / np.linalg.norm(target)
    steps, now, places = int(total / fine), 0, []
    # The first plan starts at a random time before the first sample, so the clock is not known
    while now < steps:
        length = 100 if regular else int(rng.integers(50, 151))
        left = max(total - now * fine, 0.2)
        goal = target + rng.normal(0, error, 3)
        a0 = 6 * (goal - x) / left**2 - 4 * v / left
        jerk = -12 * (goal - x) / left**3 + 6 * v / left**2
        t = np.arange(length)[:, None] * fine
        places.append(x + v * t + a0 * t**2 / 2 + jerk * t**3 / 6)
        t = length * fine
        x, v = x + v * t + a0 * t**2 / 2 + jerk * t**3 / 6, v + a0 * t + jerk * t**2 / 2
        now += length
    path = np.concatenate(places)[:steps]
    if muscle:
        share = 1 - np.exp(-fine / muscle)
        for _ in range(2):
            path = lfilter([share], [1, share - 1], path, axis=0)
    return path


def recorded(path, rng, noise, late):
    """The same as the trackers would give it: 90 samples per second, with noise and at slightly wrong times (s)."""
    t = np.arange(rng.uniform(0, 11), len(path) - 1, 1000 / 90)
    t = np.clip(t + rng.normal(0, 1000 * late, len(t)), 0, len(path) - 1)
    return path[np.round(t).astype(int)] + rng.normal(0, noise, (len(t), 3))


def rhythm(hand, window=WINDOW):
    """How the squared rate of change of the acceleration is correlated with itself after each delay."""
    if len(hand) < window + 50:
        return None
    jerk = savgol_filter(hand, window, 3, deriv=3, delta=1 / RATE, axis=0)[window // 2:-(window // 2)]
    power = np.sqrt((jerk**2).sum(-1))  # the root keeps single jumps from ruling the result
    power = power**2 / (power**2).mean()
    power = np.minimum(power, 10) - np.minimum(power, 10).mean()
    return np.array([(power[:len(power) - k] * power[k:]).mean() for k in LAGS]) / (power**2).mean()


def peak(curve):
    """The correlation at 100 ms (9 samples) minus the mean of those at 50 and 150 ms."""
    return curve[9] - (curve[4] + curve[5] + curve[13] + curve[14]) / 4


def measure(hands):
    curves = [c for c in (rhythm(h) for h in hands) if c is not None]
    return np.mean(curves, 0)


def tried(job):
    """The measure on 20 made-up people with 100 movements each, with regular and with random intervals."""
    error, late, muscle = job
    peaks = {}
    for regular in True, False:
        rng = np.random.default_rng(7)
        people = [[recorded(planned(rng, error, regular, muscle), rng, NOISE, late) for _ in range(100)] for _ in range(20)]
        peaks[regular] = np.array([peak(measure(p)) for p in people])
    apart = (peaks[True].mean() - peaks[False].mean()) / np.hypot(peaks[True].std(), peaks[False].std())
    return {"target off by (cm)": error * 100, "wrong times (ms)": late * 1000, "muscle (ms)": muscle * 1000,
            "regular": round(float(peaks[True].mean()), 4), "random": round(float(peaks[False].mean()), 4),
            "apart, in spreads between people": round(float(apart), 2)}


def person(number):
    """The measure on a person's movements without gaps, from 10 % of the top speed to 10 % again."""
    hands = []
    for m in load(number)[1]:
        speed = np.linalg.norm(savgol_filter(m[:, 7:10], 9, 2, deriv=1, delta=1 / RATE, axis=0), axis=-1)
        fast = np.flatnonzero(speed > 0.1 * speed.max())
        part = m[fast[0]:fast[-1] + 1]
        if np.diff(part[:, 0]).max() < 0.0195 and np.all(np.any(np.diff(part[:, 7:10], axis=0) != 0, axis=1)):
            hands.append(part[:, 7:10])
    return len(hands), measure(hands) if hands else None


if __name__ == "__main__":
    jobs = [(e, n, m) for e in (0.01, 0.03) for n in (0, 0.0005, 0.001) for m in (0, 0.03, 0.05)]
    with Pool(4) as pool:
        made_up = pool.map(tried, jobs, chunksize=1)
        people = [(n, c) for n, c in pool.map(person, range(1, 21)) if n >= 20]  # the rest have too many gaps
    for r in made_up:
        print(list(r.values()))
    peaks = np.array([peak(c) for _, c in people])
    result = {"made up": made_up, "recordings": {
        "people": len(people), "movements": sum(n for n, _ in people), "peak": interval(peaks), "each person": peaks.round(3).tolist(),
        "correlation after each delay": {f"{1000 * k / RATE:.0f} ms": round(float(v), 3)
                                         for k, v in enumerate(np.mean([c for _, c in people], 0))}}}
    print(json.dumps(result["recordings"]))
    (HERE / "timing.json").write_text(json.dumps(result, indent=1) + "\n")
