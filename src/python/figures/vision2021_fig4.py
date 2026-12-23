"""Figure 4 of Neilson, Neilson & Bye (2021), Vision.

A geodesic grid for the two-link arm shown (a) in joint-angle space, (b) as
hand positions and (c) in perceived visual space, seen from an eye 0.21 m to
the left of the shoulder and 0.18 m above the plane of the arm.

    python figures/vision2021_fig4.py             metres, as published
    python figures/vision2021_fig4.py --unit cm   centimetres

Matlab originals: src/matlab/Vision2021/gtggrid_thetas.m, and the scripts in
src/matlab/Vision2021/centimeters for the centimetre version, which draws every
line in black.
"""

import argparse

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc

from geodesics.arm import Arm, geodesic_grid
from geodesics.plotting import arrow_3d, save, set_matlab_view, use_paper_style
from geodesics.visual import cartesian_to_gaze

RED, BLUE = "#E00000", "#0000E0"
HIGHLIGHT = 4  # index of the coloured grid line, 400 ms from the centre
HAND = np.array([0.0, 0.33])  # m, from the shoulder
SHOULDER_FROM_EYE = np.array([0.21, 0.0, -0.18])  # m


def perceived(arm, xy):
    """Hand position as (theta, phi, ln r) seen from the eye."""
    xy = np.atleast_2d(xy)
    from_eye = np.column_stack([xy, np.zeros(len(xy))]) + SHOULDER_FROM_EYE * arm.scale
    r, theta, phi = cartesian_to_gaze(from_eye).T
    return np.column_stack([theta, phi, np.log(r)])


def crossing(p, q):
    """Joint angles where two paths cross, to the nearest saved sample."""
    d = np.linalg.norm(p.theta[:, None] - q.theta[None], axis=-1)
    return p.theta[np.unravel_index(d.argmin(), d.shape)[0]]


def arrowhead(ax, curve, colour):
    """Arrowhead at the end of a 2D curve."""
    ax.annotate("", xy=curve[-1] + 1.0 * (curve[-1] - curve[-12]), xytext=curve[-1],
                arrowprops=dict(arrowstyle="-|>", color=colour, lw=2, mutation_scale=16,
                                shrinkA=0, shrinkB=0))


def simulate_grids(arm):
    """The two grids and the joint angles of the black and the grey dot."""
    start = arm.joint_angles(HAND * arm.scale)
    grids = [geodesic_grid(arm, start, v, 1.0, published_2021_nodes=True)
             for v in [(0.5, 0.0), (0.0, 0.5)]]
    second = crossing(grids[0].lines[HIGHLIGHT][0], grids[1].lines[HIGHLIGHT][1])
    return grids, np.array([start, second])


def styled_paths(grids):
    """Every path in the grids with its colour, line width and layer."""
    for grid, own, other in zip(grids, (RED, BLUE), (BLUE, RED)):
        for i, pair in enumerate(grid.lines):
            if i == 0:
                continue  # the line through the centre is the other axis
            for p in pair:
                yield (p, other, 1.4, 3) if i == HIGHLIGHT else (p, "k", 0.5, 2)
        for p in grid.axis:
            yield p, own, 2.2, 4


def draw_grids(ax, grids, view):
    """Black grid lines, then the coloured ones on top."""
    for p, colour, width, layer in styled_paths(grids):
        ax.plot(*view(p).T, color=colour, lw=width, zorder=layer)


def main(unit="m"):
    use_paper_style()
    arm = Arm.in_unit(unit)
    s = arm.scale
    hand = HAND * s
    grids, dots = simulate_grids(arm)
    start = dots[0]
    dot_colours = ["k", "0.6"]

    fig = plt.figure(figsize=(7.2, 9.6))
    a = fig.add_axes([0.11, 0.735, 0.80, 0.225])
    b = fig.add_axes([0.11, 0.415, 0.80, 0.225])
    c = fig.add_axes([-0.06, 0.0, 1.10, 0.36], projection="3d",
                     proj_type="persp", computed_zorder=False)

    draw_grids(a, grids, lambda p: p.theta)
    a.scatter(*dots.T, c=dot_colours, s=45, zorder=6)
    for g, colour in zip(grids, (RED, BLUE)):
        arrowhead(a, g.axis[0].theta, colour)
    a.set(xlim=(-0.4, 1.4), ylim=(1.0, 3.0), yticks=np.arange(1, 3.1, 0.5),
          xlabel=r"$\theta_1$ (rad)", ylabel=r"$\theta_2$ (rad)")
    a.grid(True)
    a.set_title(r"(a) $\theta_1$-$\theta_2$ plane")

    draw_grids(b, grids, lambda p: p.xy)
    elbow = arm.l1 * np.array([np.cos(start[0]), np.sin(start[0])])
    b.plot(*np.array([(0, 0), elbow, hand]).T, color="k", lw=2.2, zorder=5)
    b.plot(*np.array([elbow, 1.5 * elbow]).T, "--", color="k", lw=1, zorder=5)
    b.scatter(*arm.hand(dots).T, c=dot_colours, s=45, zorder=6)
    for g, colour in zip(grids, (RED, BLUE)):
        arrowhead(b, g.axis[0].xy, colour)
    b.plot(0, 0, "D", color="magenta", ms=7, clip_on=False, zorder=7)
    b.set(xlim=(-0.3 * s, 0.5 * s), ylim=(0, 0.6 * s),
          xlabel=f"$x$ ({unit})", ylabel=f"$y$ ({unit})")
    b.grid(True)
    b.set_title("(b) $x$-$y$ plane")
    # the two angles of the arm
    deg = np.degrees(start)
    b.add_patch(Arc((0, 0), 0.40 * s, 0.40 * s, theta1=0, theta2=deg[0], lw=1.4, zorder=5))
    b.add_patch(Arc(elbow, 0.07 * s, 0.07 * s, theta1=deg[0], theta2=deg[0] + deg[1],
                    lw=1.4, zorder=5))
    b.text(0.23 * s, 0.035 * s, rf"$\theta_1={start[0]:.4f}$", va="center")
    b.text(0.29 * s, 0.215 * s, rf"$\theta_2={start[1]:.4f}$", va="center")
    b.text(0.012 * s, 0.04 * s, "shoulder", ha="right")
    b.annotate("hand", xy=hand, xytext=(0.055 * s, 0.14 * s),
               arrowprops=dict(arrowstyle="-|>", color="k", lw=1, shrinkB=5), zorder=6)

    draw_grids(c, grids, lambda p: perceived(arm, p.xy))
    c.scatter(*perceived(arm, arm.hand(dots)).T, c=dot_colours, s=45,
              depthshade=False, zorder=6)
    shoulder = perceived(arm, (0.0, 0.0))[0]
    c.scatter(*shoulder, marker="D", color="magenta", s=40, depthshade=False, zorder=6)
    c.text(*(shoulder + (0.04, 0, -0.02)), "shoulder", va="center")
    at_hand = perceived(arm, hand)[0]
    c.text(at_hand[0] - 0.55, at_hand[1], at_hand[2] - 0.12, "hand  ", ha="right", va="center")
    c.plot([at_hand[0] - 0.55, at_hand[0]], [at_hand[1]] * 2,
           [at_hand[2] - 0.12, at_hand[2]], color="k", lw=1, zorder=5)
    low = -1.5 + np.log(s)
    zticks = np.arange(low, low + 1.6, 0.5) if unit == "m" else np.arange(3.5, 5.0, 0.5)
    c.set(xlim=(0, 1.8), ylim=(-1.1, -0.2), zlim=(low - 0.1, low + 1.65),
          xticks=np.arange(0, 1.9, 0.2), yticks=np.arange(-1, -0.3, 0.2), zticks=zticks,
          xlabel=r"$\theta$ (rad)", ylabel=r"$\phi$ (rad)")
    c.set_zlabel(rf"$\ln\,r$ ($r$ in {unit})")
    c.set_title("(c) perceived space", y=0.93)
    c.set_box_aspect((1, 0.34, 0.34), zoom=1.45)
    set_matlab_view(c, 1.33, 34.5)
    for axis in (c.xaxis, c.yaxis, c.zaxis):
        axis.pane.set_facecolor("white")
        axis._axinfo["grid"].update(color="0.85", linewidth=0.4)
    c.zaxis.set_ticks_position("lower")
    c.zaxis.set_label_position("lower")
    for artist in c.lines + c.collections:
        artist.set_clip_on(False)  # the drawing is wider than the square 3D axes
    for g, colour in zip(grids, (RED, BLUE)):
        end = perceived(arm, g.axis[0].xy)
        step = 3 * (end[-1] - end[-5])
        arrow_3d(c, end[-1], end[-1] + step, color=colour, lw=2.2, mutation_scale=16)
    save(fig, "vision2021_fig4" if unit == "m" else f"vision2021_fig4_{unit}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--unit", choices=("m", "cm"), default="m")
    main(parser.parse_args().unit)
