"""Draw comparison.png from results.json (needs no recordings).

    python studies/recorded_reaches/figure.py
"""

# Shows: Recorded reaches against geodesics: paths, following per person, learning, shoulder.
# Methods:
# 1. Average hand paths of eight people moving a virtual pendulum, blocks 6 to 10.
# 2. Following: the bend of each recorded path as a share of the bend of the geodesic
#    between the same two points, by least squares, for each person.
# 3. Bars are bootstrap 95 % intervals of the mean over people.
# 4. The map repeats the calculation for free reaches at every assumed shoulder position,
#    averaged over 20 people, with the arm 1.0 times the size in the 2015 paper.

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import analyse as study

HERE = Path(__file__).parent
BLUE, ORANGE, GREY, INK = "#1F5FA8", "#C4540A", "#767676", "#222222"
GROUPS = ["Free reaches\n(20 people)", "Heavy object,\nseen and felt (8)",
          "Heavy object,\nfelt only (8)", "Point mass,\nfelt only (8)"]
STYLE = {"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8,
         "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.spines.top": False,
         "axes.spines.right": False, "legend.frameon": False, "axes.titlelocation": "left"}


def interval(values, rng):
    values = np.asarray(values)
    boot = values[rng.integers(len(values), size=(10_000, len(values)))].mean(1)
    return values.mean(0), np.quantile(boot, 0.025, axis=0), np.quantile(boot, 0.975, axis=0)


def paths(ax, people):
    average = np.mean([p["average"] for p in people], 0)
    first = [i for i, (a, b) in enumerate(study.PAIRS) if a < b]
    a, b = ([study.PAIRS[i][k] for i in first] for k in (0, 1))
    start, end = study.TARGETS[a], study.TARGETS[b]
    styles = {"geodesic": (BLUE, "-", 2.2, "Geodesic"),
              "joint line": (GREY, ":", 1.6, "Straight in joint angles"),
              "hand line": (GREY, "--", 1.1, "Straight hand path")}
    for model, (colour, dash, width, name) in styles.items():
        for i, p in enumerate(study.predict(model, study.PENDULUM, start, end, 60)):
            ax.plot(*(100 * p.T), dash, color=colour, lw=width, label=name if i == 0 else None)
    for k in range(6):
        ax.plot(*(100 * average[k].T), color=ORANGE, lw=1.3,
                label="Recorded, there and back" if k == 0 else None)
    ax.plot(*(100 * study.TARGETS.T), "o", ms=7, mfc="white", mec=INK, zorder=5)
    ax.set(aspect="equal", xlabel="Left to right (cm)", ylabel="Distance from pivot (cm)",
           title="Object seen and felt: average paths", xlim=(-19, 24), ylim=(6, 40))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncols=2, columnspacing=1,
              handlelength=1.8)


def following(ax, sets, rng):
    for i, values in enumerate(sets):
        x = i + 0.26 * np.linspace(-1, 1, len(values))
        ax.plot(x, np.sort(values), "o", ms=3.5, color=ORANGE, alpha=0.55, mew=0)
        mean, low, high = interval(values, rng)
        ax.errorbar(i + 0.38, mean, [[mean - low], [high - mean]], fmt="D", ms=5,
                    color=INK, capsize=3, lw=1.3)
    reference(ax)
    ax.set_xticks(range(4), GROUPS, fontsize=8)
    ax.set(xlim=(-0.5, 3.6), ylim=(-0.3, 1.35), ylabel="Following the geodesic",
           title="Each person (dots), mean and 95 % interval")


def reference(ax):
    ax.axhline(1, color=BLUE, lw=1.2, zorder=0)
    ax.axhline(0, color=GREY, lw=1.1, ls="--", zorder=0)


def learning(ax, groups, rng):
    names = ["Heavy object, seen and felt", "Heavy object, felt only", "Point mass, felt only"]
    for people, name, colour, mark, shift in zip(groups, names, (ORANGE, INK, GREY), "Dsv",
                                                 (-0.12, 0, 0.12)):
        mean, low, high = interval([p["score"]["gain blocks"] for p in people], rng)
        ax.errorbar(np.arange(1, 11) + shift, mean, [mean - low, high - mean], color=colour,
                    fmt=mark + "-", ms=4, lw=1.2, elinewidth=0.8, label=name)
    reference(ax)
    ax.set(xlabel="Practice block (48 movements each)", ylabel="Following the geodesic",
           title="Learning the object", xticks=range(1, 11), ylim=(-0.3, 1.35))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncols=1, handlelength=2)


def shoulder(ax, free, figure):
    setups = study.setups()
    gains = np.mean([np.array(p["map"]["gain"], float) for p in free], 0)
    table = np.array([[gains[setups.index((d, b, 1.0))] for b in study.BEARINGS]
                      for d in study.DISTANCES])
    x, y = np.degrees(study.BEARINGS), 100 * study.DISTANCES
    mesh = ax.pcolormesh(x, y, table, cmap="PuOr_r", vmin=-1, vmax=1, shading="nearest")
    for i, j in np.ndindex(table.shape):
        ax.text(x[j], y[i], f"{table[i, j]:.1f}".replace("-0.0", "0.0").replace("-", "\u2212"),
                ha="center", va="center", fontsize=8, color=INK)
    ax.set(xlabel="Direction to the targets (degrees, 90 = ahead)",
           ylabel="Shoulder to targets (cm)", title="Free reaches: the assumed shoulder matters",
           xticks=x, yticks=y)
    bar = figure.colorbar(mesh, ax=ax, ticks=[-1, 0, 1], shrink=0.9)
    bar.set_label("Following the geodesic")


def draw():
    result = json.loads((HERE / "results.json").read_text())["people"]
    rng = np.random.default_rng(2015)
    groups = [[p for p in result["object"] if p["group"] == g] for g in (1, 2, 3)]
    plt.rcParams.update(STYLE)
    figure, axes = plt.subplots(2, 2, figsize=(9.2, 8), layout="constrained")
    paths(axes[0, 0], groups[0])
    following(axes[0, 1], [[p["score"]["gain"] for p in g] for g in [result["free"], *groups]],
              rng)
    learning(axes[1, 0], groups, rng)
    shoulder(axes[1, 1], result["free"], figure)
    for ax, letter in zip(axes.flat, "abcd"):
        ax.text(-0.13, 1.03, letter, transform=ax.transAxes, fontsize=10, fontweight="bold")
    return figure


if __name__ == "__main__":
    draw().savefig(HERE / "comparison.png", dpi=200)
