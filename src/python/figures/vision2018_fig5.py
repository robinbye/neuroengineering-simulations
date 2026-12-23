"""Figure 5 of Neilson, Neilson & Bye (2018), Vision.

Geodesics of perceived space that start in the horizontal plane, (a, c) 1 m
and (b, d) 5 m from the egocentre. Dots mark 500 ms intervals. Arrows in (c)
and (d) are the unit-length initial velocities.
Matlab original: src/matlab/Vision2018/fig5plot.m
"""

import matplotlib.pyplot as plt
import numpy as np

from geodesics.plotting import draw_fan, save, use_paper_style
from geodesics.visual import fan, simulate


def main():
    use_paper_style()
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 7.2), layout="constrained")
    for col, r0 in enumerate((1.0, 5.0)):
        family = simulate((r0, np.pi / 2, 0.0), fan("xy"), 3.4 * r0, dt=0.05)
        full, zoom = axes[:, col]
        for ax in (full, zoom):
            draw_fan(ax, family.xyz[..., :2], dot_every=10)
            ax.set_aspect("equal")
            ax.grid(True)
        full.set(xlim=(-10, 10), ylim=(-10, 10), title=f"({'ab'[col]})",
                 xticks=range(-10, 11, 2), yticks=range(-10, 11, 2))
        v = family.velocity
        zoom.quiver(np.zeros(len(v)), np.full(len(v), r0), v[:, 0], v[:, 1],
                    angles="xy", scale_units="xy", scale=1, width=0.003,
                    headwidth=5, headlength=6, color="0.35", zorder=3)
        zoom.set(xlim=(-2, 2), ylim=(r0 - 2, r0 + 2), title=f"({'cd'[col]})",
                 xticks=range(-2, 3), yticks=np.arange(r0 - 2, r0 + 3), xlabel="$x$ (m)")
    for ax in axes[:, 0]:
        ax.set_ylabel("$y$ (m)")
    save(fig, "vision2018_fig5")


if __name__ == "__main__":
    main()
