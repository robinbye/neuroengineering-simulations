"""The web page must show the same curves as the figure scripts."""

import json

import interactive
import numpy as np
import vision2018_fig6
import vision2018_fig7
import vision2021_fig4
from scipy.spatial import cKDTree

from geodesics.arm import Arm
from geodesics.plotting import clip_to_box


def page_points(panel):
    """All curve points on the page, without the gaps."""
    return visible(np.concatenate([np.array(line["xyz"], float).T for line in panel["lines"]]))


def visible(xyz):
    return xyz[~np.isnan(xyz).any(axis=1)]


def test_page_has_the_curves_of_the_figures():
    text = interactive.DATA.read_text(encoding="utf-8")
    page = json.loads(text.split("window.FIGURES = ")[1].rstrip(";\n"))
    expected = {}
    for name, figure in (("sphere", vision2018_fig6), ("tilted", vision2018_fig7)):
        for letter, (_, xyz) in zip("ab", figure.panels()):
            expected[f"{name}-{letter}"] = clip_to_box(xyz, figure.LIMITS).reshape(-1, 3)
    arm = Arm.in_unit("m")
    grids, _ = vision2021_fig4.simulate_grids(arm)
    expected["perceived"] = np.concatenate(
        [vision2021_fig4.perceived(arm, path.xy)
         for path, *_ in vision2021_fig4.styled_paths(grids)])
    assert page.keys() == expected.keys()
    for name, xyz in expected.items():
        shown, xyz = page_points(page[name]), visible(xyz)
        assert shown.shape == xyz.shape, name
        # The page groups curves by style, so look up each point's nearest match.
        there, _ = cKDTree(shown).query(xyz)
        back, _ = cKDTree(xyz).query(shown)
        assert max(there.max(), back.max()) < 1e-3, name
