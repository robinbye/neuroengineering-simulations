"""Figure 6 of Neilson, Neilson & Bye (2015), Human Movement Science.

Geodesic grids for the two-link arm. (a, b) Grid that is square in the plane
of the hand. (c, d) Grid that is square in joint-angle space.
Matlab original: src/matlab/HMS2015/gtggrid_hv.m
"""

import matplotlib.pyplot as plt
import numpy as np

from geodesics.arm import Arm, geodesic_grid
from geodesics.plotting import save, use_paper_style

THETA_LABELS = (r"$\theta_1$ (rad)", r"$\theta_2$ (rad)")
XY_LABELS = ("$x$ (m)", "$y$ (m)")


def draw_grid(ax, arm, grids, view):
    for grid in grids:
        for pair in grid.lines:
            for p in pair:
                ax.plot(*getattr(p, view).T, color="k", lw=0.7)
        for p in grid.axis:
            ax.plot(*getattr(p, view).T, color="k", lw=1.6)
        nodes = grid.nodes if view == "theta" else arm.hand(grid.nodes)
        ax.plot(*nodes.T, "o", mfc="none", mec="k", ms=4, mew=0.8)


def main():
    use_paper_style()
    arm = Arm()
    start = arm.joint_angles((0.0, 0.33))
    to_joint = np.linalg.inv(arm.jacobian(start))
    hand = [geodesic_grid(arm, start, to_joint @ v, 1.5, turn="hand")
            for v in [(0.2, 0.0), (0.0, 0.2)]]
    joint = [geodesic_grid(arm, start, (0.5, 0.0), 1.5),
             geodesic_grid(arm, start, (0.0, 0.5), 3.0)]

    # grids, quantity, title, axis limits, positions of the alpha and beta labels
    panels = [
        (hand, "xy", "(a) $x$-$y$ plane", (-0.22, 0.235, 0.19, 0.46),
         (0.192, 0.3335), (-0.03, 0.44)),
        (hand, "theta", r"(b) $\theta_1$-$\theta_2$ plane", (-0.18, 1.22, 1.5, 2.58),
         (1.13, 1.93), (-0.02, 2.47)),
        (joint, "theta", r"(c) $\theta_1$-$\theta_2$ plane", (-0.15, 1.0, 1.7, 2.4),
         (0.905, 2.02), (0.34, 2.33)),
        (joint, "xy", "(d) $x$-$y$ plane", (-0.16, 0.24, 0.24, 0.42),
         (0.199, 0.3245), (0.034, 0.404)),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 5.8), layout="constrained")
    for ax, (grids, view, title, limits, alpha, beta) in zip(axes.flat, panels):
        draw_grid(ax, arm, grids, view)
        ax.plot(*(start if view == "theta" else arm.hand(start)), "o", color="k", ms=5)
        ax.axis(limits)
        ax.locator_params(nbins=6)
        ax.set_title(title)
        xlabel, ylabel = THETA_LABELS if view == "theta" else XY_LABELS
        ax.set(xlabel=xlabel, ylabel=ylabel)
        for text, at in ((r"$\alpha$", alpha), (r"$\beta$", beta)):
            ax.text(*at, text, fontsize=13, ha="center", va="center",
                    bbox=dict(fc="white", ec="none", pad=0.4))
    save(fig, "hms2015_fig6")


if __name__ == "__main__":
    main()
