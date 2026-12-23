"""Shared Matplotlib settings and drawing helpers for the paper figures."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import proj3d

OUTPUT = Path(__file__).resolve().parents[1] / "output"


def use_paper_style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
        "xtick.labelsize": 8, "ytick.labelsize": 8,
        "mathtext.fontset": "cm", "axes.linewidth": 0.6,
        "xtick.direction": "in", "ytick.direction": "in",
        "grid.linewidth": 0.4, "grid.color": "0.85", "axes.axisbelow": True,
    })


def save(fig, name: str) -> Path:
    OUTPUT.mkdir(exist_ok=True)
    path = OUTPUT / f"{name}.png"
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    print(path)
    return path


def clip_to_box(xyz, limits) -> np.ndarray:
    """Hide points outside ``limits``; Matplotlib does not clip 3D lines."""
    lo, hi = np.array(limits, float).T
    inside = ((xyz >= lo - 1e-6) & (xyz <= hi + 1e-6)).all(axis=-1)
    return np.where(inside[..., None], xyz, np.nan)


def set_matlab_view(ax, azimuth: float = -37.5, elevation: float = 30.0) -> None:
    """Matlab measures azimuth from the negative y axis."""
    ax.view_init(elev=elevation, azim=azimuth - 90)


def arrow_3d(ax, tail, tip, **style) -> None:
    """Arrow with a flat, filled head in a 3D plot.

    Call it after the limits, box aspect and view are set, because the end
    points are projected once.
    """
    (x0, x1), (y0, y1), _ = proj3d.proj_transform(*np.transpose([tail, tip]), ax.get_proj())
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), annotation_clip=False, zorder=7,
                arrowprops=dict(arrowstyle="-|>", shrinkA=0, shrinkB=0) | style)


def draw_fan(ax, xyz, dot_every: int, limits=None) -> None:
    """Draw geodesics with time dots and thicker lines at 0, 90, 180, 270 deg.

    ``xyz`` has shape (k, n, 2) or (k, n, 3) with one geodesic every 360/k deg.
    """
    if limits is not None:
        xyz = clip_to_box(xyz, limits)
    thick = range(0, len(xyz), len(xyz) // 4)
    size = 1.0 if xyz.shape[-1] == 2 else 1.4
    for i, curve in enumerate(xyz):
        ax.plot(*curve.T, color="k", lw=1.1 if i in thick else 0.5)
        ax.plot(*curve[::dot_every].T, "o", color="k", ms=size, mew=0)
