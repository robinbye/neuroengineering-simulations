"""Curves for the interactive web page with the 3D figures.

Writes docs/figures.js, which docs/index.html draws. The simulations are the
ones behind the still images: Figures 6 and 7 of the 2018 paper and panel (c)
of Figure 4 of the 2021 paper.
"""

import json
from pathlib import Path

import numpy as np
import vision2018_fig6
import vision2018_fig7
import vision2021_fig4

from geodesics.arm import Arm
from geodesics.plotting import clip_to_box
from geodesics.visual import gaze_to_cartesian

DATA = Path(__file__).resolve().parents[3] / "docs" / "figures.js"
DOT_EVERY = 10  # samples, 500 ms
STEP = 0.05  # s between samples in the visual-space figures


def rounded(values, decimals):
    """Nested lists for JSON, with None where a point is hidden."""
    values = np.round(np.asarray(values, float), decimals)
    return np.where(np.isnan(values), None, values.astype(object)).tolist()


def joined(curves, colour, width, decimals):
    """Several curves of one style as a single line with gaps."""
    gap = np.full((1, 3), np.nan)
    xyz = np.concatenate([part for c in curves for part in (c, gap)][:-1])
    return {"colour": colour, "width": width, "xyz": rounded(xyz.T, decimals)}


def fan_panel(start, xyz, limits):
    """Geodesics with time dots, as drawn by geodesics.plotting.draw_fan."""
    k, n, _ = xyz.shape
    xyz = clip_to_box(xyz, limits)
    thick = np.arange(k) % (k // 4) == 0
    dots = xyz[:, ::DOT_EVERY]
    seconds = np.tile(np.arange(n)[::DOT_EVERY] * STEP, k)
    dots = dots.reshape(-1, 3)
    seen = ~np.isnan(dots[:, 0])
    return {
        "lines": [joined(xyz[~thick], "#000", 0.5, 3), joined(xyz[thick], "#000", 1.1, 3)],
        "dots": {"xyz": rounded(dots[seen].T, 3), "seconds": rounded(seconds[seen], 1)},
        "gaze": rounded(gaze_to_cartesian((2.0, *start[1:])), 4),
        "limits": limits,
    }


def perceived_panel():
    """The arm's grid as seen from the eye, in (theta, phi, ln r)."""
    arm = Arm.in_unit("m")
    grids, dots = vision2021_fig4.simulate_grids(arm)

    def view(xy):
        return vision2021_fig4.perceived(arm, xy)

    styles = {}
    for path, colour, width, _ in vision2021_fig4.styled_paths(grids):
        styles.setdefault((colour, width), []).append(view(path.xy))
    arrows = []
    for grid, colour in zip(grids, (vision2021_fig4.RED, vision2021_fig4.BLUE)):
        end = view(grid.axis[0].xy)
        arrows.append({"colour": colour, "from": rounded(end[-1], 4),
                       "to": rounded(end[-1] + 3 * (end[-1] - end[-5]), 4)})
    return {
        "lines": [joined(curves, "#000" if colour == "k" else colour, width, 4)
                  for (colour, width), curves in styles.items()],
        "hands": rounded(view(arm.hand(dots)), 4),
        "shoulder": rounded(view((0.0, 0.0))[0], 4),
        "arrows": arrows,
        "limits": ((0, 1.8), (-1.1, -0.2), (-1.6, 0.15)),
    }


def main():
    panels = {"perceived": perceived_panel()}
    for name, figure in (("sphere", vision2018_fig6), ("tilted", vision2018_fig7)):
        for letter, (start, xyz) in zip("ab", figure.panels()):
            panels[f"{name}-{letter}"] = fan_panel(start, xyz, figure.LIMITS)
    text = json.dumps(panels, separators=(",", ":"), allow_nan=False)
    DATA.write_text("// Made by src/python/figures/interactive.py. Do not edit.\n"
                    f"window.FIGURES = {text};\n", encoding="utf-8")
    print(DATA)


if __name__ == "__main__":
    main()
