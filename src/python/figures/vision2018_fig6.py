"""Figure 6 of Neilson, Neilson & Bye (2018), Vision.

Geodesics that start at right angles to the line of gaze stay on a sphere
around the egocentre. The starting point is 5 m away, (a) level with the eye
and (b) raised by 45 degrees. Dots mark 500 ms intervals.
Matlab original: src/matlab/Vision2018/fig6plot.m
"""

import matplotlib.pyplot as plt
import numpy as np

from geodesics.plotting import arrow_3d, draw_fan, save, set_matlab_view, use_paper_style
from geodesics.visual import fan, gaze_to_cartesian, simulate, tilt_to_gaze


LIMITS = ((-5, 5),) * 3


def panels():
    """Starting point and geodesics, shape (k, n, 3), of panels (a) and (b)."""
    for elevation in (0.0, np.pi / 4):
        start = (5.0, np.pi / 2, elevation)
        yield start, simulate(start, tilt_to_gaze(fan("xz"), start), 17.0).xyz


def draw_egocentre(ax, start, length=2.0):
    """Dot at the egocentre and an arrow towards the starting point."""
    ax.scatter(0, 0, 0, color="k", s=22, depthshade=False)
    tip = gaze_to_cartesian((length, start[1], start[2]))
    arrow_3d(ax, (0, 0, 0), tip, color="k", lw=2, mutation_scale=11)


def label_axes(ax, title):
    ax.set_title(title, y=1.0)
    ax.set(xlabel="$x$ (m)", ylabel="$y$ (m)", zlabel="$z$ (m)")
    ax.tick_params(pad=0)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor("white")
        axis._axinfo["grid"].update(color="0.88", linewidth=0.4)


def main():
    use_paper_style()
    fig = plt.figure(figsize=(7.2, 3.9))
    for i, (start, xyz) in enumerate(panels()):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d", proj_type="ortho")
        draw_fan(ax, xyz, dot_every=10)
        ax.set(xlim=LIMITS[0], ylim=LIMITS[1], zlim=LIMITS[2], xticks=range(-4, 5, 2),
               yticks=range(-4, 5, 2), zticks=range(-4, 5, 2))
        ax.set_box_aspect((1, 1, 1), zoom=1.0)
        set_matlab_view(ax)
        draw_egocentre(ax, start)
        label_axes(ax, f"({'ab'[i]})")
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.08, top=0.94, wspace=0.15)
    save(fig, "vision2018_fig6")


if __name__ == "__main__":
    main()
