"""Draw comparison_c.png from results_c.json (needs no recordings).

    python studies/recorded_reaches/figure_c.py
"""

# Shows: Pointing with measured joint angles: error of three models, and whether it depends on inertia and zero angles.
# Methods:
# 1. Error is the RMS distance between recorded and predicted hand path, in per cent of the reach.
# 2. Each dot is one of 17 people; bars are bootstrap 95 % intervals of the mean.
# 3. The right panel repeats the comparison with other inertias and joint zeros, per person, as differences.

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from figure import BLUE, GREY, INK, ORANGE, STYLE, interval
from four_joints import MODELS

HERE = Path(__file__).parent
NAMES = {"score": "Main result (flexion + 20°)", "score forearm x0.5": "Forearm half as heavy",
         "score forearm x2": "Forearm twice as heavy",
         "score upper arm x2": "Upper arm twice as heavy",
         "score lengthwise x10": "Lengthwise inertia × 10",
         "score motors": "Inertia of motors added",
         "score flexion +0": "Flexion zero as recorded", "score flexion +10": "Flexion + 10°",
         "score flexion +30": "Flexion + 30°", "score elbow +20": "Elbow + 20° instead"}


def errors(ax, people, rng):
    table = np.array([[p["score"][m] for m in MODELS] for p in people])
    for row in table:
        ax.plot(range(3), row, "-o", color=ORANGE, alpha=0.35, ms=3.5, lw=0.8, mew=0)
    mean, low, high = interval(table, rng)
    ax.errorbar(np.arange(3) + 0.13, mean, [mean - low, high - mean], fmt="D", ms=6,
                color=INK, capsize=3, lw=1.4)
    ax.set_xticks(range(3), ["Geodesic", "Straight in\njoint angles", "Straight\nhand path"])
    ax.set(xlim=(-0.35, 2.45), ylim=(0, None), ylabel="Error (% of the reach)",
           title="Each person (lines), mean and 95 % interval")


def differences(ax, people, rng):
    y = -np.arange(len(NAMES))
    for other, colour, mark, shift in (("hand line", BLUE, "o", 0.13),
                                       ("joint line", GREY, "s", -0.13)):
        d = np.array([[p[k]["geodesic"] - p[k][other] for k in NAMES] for p in people])
        mean, low, high = interval(d, rng)
        label = "straight hand path" if other == "hand line" else "straight joint line"
        ax.errorbar(mean, y + shift, xerr=[mean - low, high - mean], fmt=mark, ms=5, color=colour,
                    capsize=3, lw=1.3, label="Against the " + label)
    ax.axvline(0, color=INK, lw=0.9)
    ax.set_yticks(y, NAMES.values())
    ax.set(xlabel="Error of the geodesic minus error of the other (points)\n"
           "left of 0: the geodesic is better", title="Other inertias and zero angles",
           ylim=(y[-1] - 0.5, 0.5))
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.2), ncols=1)


def draw():
    people = json.loads((HERE / "results_c.json").read_text())["people"]
    rng = np.random.default_rng(2015)
    plt.rcParams.update(STYLE)
    figure, axes = plt.subplots(1, 2, figsize=(9.2, 5), layout="constrained")
    errors(axes[0], people, rng)
    differences(axes[1], people, rng)
    for ax, letter in zip(axes, "ab"):
        ax.text(-0.13, 1.04, letter, transform=ax.transAxes, fontsize=10, fontweight="bold")
    return figure


if __name__ == "__main__":
    draw().savefig(HERE / "comparison_c.png", dpi=200)
