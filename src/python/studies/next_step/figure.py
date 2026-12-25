"""Draw ``prediction.png`` from ``prediction.json``."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).parent
NAMES = {"geodesic": "Geodesic\nof the arm", "straight hand": "Straight\nhand path",
         "constant turning": "Constant turning\n(no inertia)", "joint angles": "Straight in\njoint angles"}

main = json.loads((HERE / "prediction.json").read_text())["main"]
people = np.array([[p["error"][m] for m in NAMES] for p in main["each person"].values()])
fig, ax = plt.subplots(figsize=(7, 4.4), dpi=200)
ax.plot(range(4), people.T, color="#b8c0c8", lw=0.8, zorder=1)
for x, m in enumerate(NAMES):
    mean, low, high = main["error %"][m]
    color = "#c8553d" if m == "geodesic" else "#33658a"
    ax.scatter(np.full(len(people), x), people[:, x], s=12, color=color, alpha=0.45, zorder=2, lw=0)
    ax.errorbar(x, mean, [[mean - low], [high - mean]], fmt="o", ms=8, color=color, capsize=5, lw=2, zorder=3)
    ax.annotate(f"{mean:.1f} %", (x, mean), xytext=(13, -4), textcoords="offset points", color=color, weight="bold", zorder=4,
                bbox={"fc": "white", "ec": "none", "pad": 1.5, "alpha": 0.9})
ax.set_xticks(range(4), NAMES.values())
ax.set_xlim(-0.4, 3.6)
ax.set_ylim(0, None)
ax.set_ylabel("Error, % of the distance moved")
ax.set_title("How far the arm is from where the last 0.1 s says it will be", fontsize=11, loc="left")
ax.spines[["top", "right"]].set_visible(False)
fig.text(0.01, 0.01, "Lines: each of 20 people. Large dots: mean with 95 % interval. Data: Lento et al. 2024.", fontsize=7, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(HERE / "prediction.png")
