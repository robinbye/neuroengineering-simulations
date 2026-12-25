"""Read the recordings and cut them into single movements.

A movement is a dict of arrays, one row per movement; ``path`` holds 101 points at
equal distances along the hand's path, ``progress`` the share of the path covered
at 101 equally spaced times.
"""

from __future__ import annotations

import zipfile
from io import BytesIO
from pathlib import Path

import numpy as np
from scipy.io import loadmat
from scipy.signal import butter, filtfilt

from geodesics.reach import even_spacing

DATA = Path(__file__).parent / "data"
SAMPLES = 101
# The published conversion of data set A names the directions wrongly. The codebook of
# the original data numbers them up, right, down, left; the conversion read the
# numbers as up, down, left, right. The recorded hand and target agree with the codebook.
DIRECTION = {"up": "up", "down": "right", "left": "down", "right": "left"}
CUE = {"right": (1, 0), "up": (0, 1), "left": (-1, 0), "down": (0, -1)}


def smooth(xy, rate, cutoff=6.0):
    b, a = butter(2, cutoff / (rate / 2))
    return filtfilt(b, a, xy, axis=0)


def bout(speed, peak, share=0.1):
    """First and last sample around ``peak`` where the speed exceeds a share of it."""
    below = speed < share * speed[peak]
    before, after = np.flatnonzero(below[:peak]), np.flatnonzero(below[peak:])
    if not len(before) or not len(after):
        return None
    return before[-1], peak + after[0]


def describe(xy, rate):
    """Path, progress, duration and straightness of one movement."""
    step = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    s = np.r_[0, np.cumsum(step)]
    t = np.linspace(0, 1, len(s))
    chord = np.linalg.norm(xy[-1] - xy[0])
    return dict(path=even_spacing([xy], SAMPLES)[0],
                progress=np.interp(np.linspace(0, 1, SAMPLES), t, s / s[-1]),
                duration=(len(xy) - 1) / rate, chord=chord, ratio=s[-1] / chord)


def stack(rows):
    return {k: np.array([r[k] for r in rows]) for k in rows[0]}


def usable(m):
    return 0.2 <= m["duration"] <= 4 and m["ratio"] <= 1.5


def free_reaches(person: int):
    """Data set A: movements of one person in pixels, x to the right, y away."""
    file = np.load(DATA / "A" / f"person{person:02d}.npz")
    rate = float(file["rate"])
    xy = smooth(np.stack([file["x"], file["y"]], -1).astype(float), rate)
    tracked = file["valid"] > 0.5
    speed = np.linalg.norm(np.gradient(xy, 1 / rate, axis=0), axis=1)
    onset, rows, why = file["onset"], [], {}
    for i, name in enumerate(file["label"]):
        stop = min(onset[i + 1] if i + 1 < len(onset) else np.inf, onset[i] + 12)
        first, last = int(onset[i] * rate), min(int(stop * rate), len(xy))
        direction, pace, distance = str(name).split("_")
        direction = DIRECTION[direction]
        ends = bout(speed[first:last], int(np.argmax(speed[first:last])))
        reason = "no clear start or end"
        if ends:
            p, q = first + ends[0], first + ends[1]
            chord = xy[q] - xy[p]
            if q - p < 4 or np.linalg.norm(chord) < 40:
                reason = "short"
            elif not tracked[p:q + 1].all():
                reason = "tracking lost"
            elif chord @ np.array(CUE[direction]) < np.sqrt(0.5) * np.linalg.norm(chord):
                reason = "wrong direction"
            else:
                m = describe(xy[p:q + 1], rate)
                reason = None if usable(m) else "duration or detour"
        if reason:
            why[reason] = why.get(reason, 0) + 1
            continue
        out = np.abs(file["target"][i]).max() < 10  # where the dot was before it moved
        rows.append(dict(m, trial=i, out=out, direction=direction, pace=pace,
                         distance=distance))
    return stack(rows), len(onset), why


def object_reaches(group: int, person: int):
    """Data set B: movements in metres, the base of the pendulum at the origin.

    The file is turned by half a turn and shifted against the figures of the paper.
    The three targets are 0 left, 1 far and 2 right, as in the figures.
    """
    targets = np.array([[-0.15, 0.17], [0.0, 0.37], [0.20, 0.17]])
    with zipfile.ZipFile(DATA / "B.zip") as z:
        d = loadmat(BytesIO(z.read(f"G{group}/S{person}.mat")))["Data"]
    rows, seen, why = [], 0, {}
    for t in np.split(d, np.flatnonzero(np.diff(d[:, 0] * 100 + d[:, 1])) + 1):
        if t[0, 1] < 2:  # the first trial of a block does not count (readme)
            continue
        seen += 1
        xy = smooth(np.stack([-t[:, 3], 0.20 - t[:, 4]], -1), 100.0) if len(t) > 15 else None
        ends = None
        if xy is not None:
            speed = np.linalg.norm(np.gradient(xy, 0.01, axis=0), axis=1)
            # The last sample below 10 % before the peak and the first one after it,
            # except that people slow down on the way: take the outermost ones.
            fast = np.flatnonzero(speed > 0.1 * speed.max())
            ends = fast[0], fast[-1]
            m = describe(xy[ends[0]:ends[1] + 1], 100.0)
            a = np.linalg.norm(targets - xy[ends[0]], axis=1).argmin()
            b = np.linalg.norm(targets - xy[ends[1]], axis=1).argmin()
        if ends is None or a == b or not usable(m):
            why["unusable"] = why.get("unusable", 0) + 1
            continue
        rows.append(dict(m, block=int(t[0, 0]), trial=int(t[0, 1]), a=a, b=b))
    return stack(rows), seen, why
