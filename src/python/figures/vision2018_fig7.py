"""Figure 7 of Neilson, Neilson & Bye (2018), Vision.

Geodesics from a point 5 m away and raised by 45 degrees. (a) Initial
velocities in the vertical xz plane, which is tilted from the line of gaze.
(b) Initial velocities at right angles to the line of gaze, as in Figure 6b.
Matlab original: src/matlab/Vision2018/fig7plotSC.m
"""

import matplotlib.pyplot as plt
import numpy as np
from vision2018_fig6 import draw_egocentre, label_axes

from geodesics.plotting import draw_fan, save, set_matlab_view, use_paper_style
from geodesics.visual import fan, simulate, tilt_to_gaze

LIMITS = ((-8, 8), (-5, 5), (-6, 10))


def panels():
    """Starting point and geodesics, shape (k, n, 3), of panels (a) and (b)."""
    start = (5.0, np.pi / 2, np.pi / 4)
    for velocities in (fan("xz"), tilt_to_gaze(fan("xz"), start)):
        yield start, simulate(start, velocities, 8.5).xyz


def main():
    use_paper_style()
    fig = plt.figure(figsize=(7.2, 4.4))
    for i, (start, xyz) in enumerate(panels()):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d", proj_type="ortho")
        draw_fan(ax, xyz, dot_every=10, limits=LIMITS)
        ax.set(xlim=LIMITS[0], ylim=LIMITS[1], zlim=LIMITS[2], xticks=range(-6, 9, 2),
               yticks=range(-4, 5, 2), zticks=range(-6, 11, 2))
        ax.set_box_aspect((16, 10, 16), zoom=1.0)
        set_matlab_view(ax)
        draw_egocentre(ax, start)
        label_axes(ax, f"({'ab'[i]})")
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.06, top=0.94, wspace=0.15)
    save(fig, "vision2018_fig7")


if __name__ == "__main__":
    main()
