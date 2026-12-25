*This repository is in honour of the late Peter D. Neilson and his wife Megan D. Neilson.*

# The Riemannian Geometry Theory of Human Movement and Visual Perception

Simulations of geodesics in arm movement and in perceived visual space, from
four papers by Peter D. Neilson, Megan D. Neilson and Robin T. Bye.

**[Try it in your browser: moving objects as we see them](https://robinbye.github.io/neuroengineering-simulations/air-hockey/)**.
It has two parts:

* **[Air hockey](https://robinbye.github.io/neuroengineering-simulations/air-hockey/#watch):** watch or drag a puck and see how its size, speed and path look
  to an observer, or let the arm of the 2015 paper hit it into the goal.
* **[Thrown ball](https://robinbye.github.io/neuroengineering-simulations/air-hockey/#ball):** watch a ball that gravity pulls down, thrown from up to 30 m away,
  or let an arm with four joint angles catch it.

[![An observer watches a moving puck in a 3D room, next to the same scene through the observer's eyes](docs/air-hockey/preview.jpg)](https://robinbye.github.io/neuroengineering-simulations/air-hockey/)

**[Turn the 3D figures yourself](https://robinbye.github.io/neuroengineering-simulations/)**:
the original interactive figures, Figures 6 and 7 of the 2018 paper and
Figure 4 of the 2021 paper.

> [!WARNING]
> This Python port from the original Matlab and Simulink programs and the wiki were
> automatically created by Claude, an AI model from Anthropic, with
> [Robin T. Bye](https://github.com/robinbye) guiding the process. Claude has run the code and its automatic tests, and
> all of them pass. The arm movements agree with the saved Matlab curves to within
> rounding error, and the paths in visual space to within 0.04 %
> ([details](#how-well-the-python-version-matches)). The authors have not yet run and tested the code themselves. Because the code
> and the wiki were generated automatically by an AI model, they may contain mistakes
> that have not been noticed yet. Where they differ from the published papers or the original
> programs, trust the originals.

## The papers

1. Neilson, P. D., Neilson, M. D., & Bye, R. T. (2015). A Riemannian geometry theory of human movement: The geodesic synergy hypothesis. *Human Movement Science*, 44, 42–72.
   [doi:10.1016/j.humov.2015.08.010](https://doi.org/10.1016/j.humov.2015.08.010) · [wiki page](https://github.com/robinbye/neuroengineering-simulations/wiki/Paper-2015-Geodesic-synergies)
2. Neilson, P. D., Neilson, M. D., & Bye, R. T. (2018). A Riemannian Geometry Theory of Three-Dimensional Binocular Visual Perception. *Vision*, 2(4), 43.
   [doi:10.3390/vision2040043](https://doi.org/10.3390/vision2040043) · [wiki page](https://github.com/robinbye/neuroengineering-simulations/wiki/Paper-2018-Visual-perception)
3. Neilson, P. D., Neilson, M. D., & Bye, R. T. (2021). A Riemannian Geometry Theory of Synergy Selection for Visually-Guided Movement. *Vision*, 5(2), 26.
   [doi:10.3390/vision5020026](https://doi.org/10.3390/vision5020026) · [wiki page](https://github.com/robinbye/neuroengineering-simulations/wiki/Paper-2021-Synergy-selection)
4. Neilson, P. D., Neilson, M. D., & Bye, R. T. (2022). The Riemannian Geometry Theory of Visually-Guided Movement Accounts for Afterimage Illusions and Size Constancy. *Vision*, 6(2), 37.
   [doi:10.3390/vision6020037](https://doi.org/10.3390/vision6020037) · [wiki page](https://github.com/robinbye/neuroengineering-simulations/wiki/Paper-2022-Afterimages)

Each wiki page has a summary and shows how to reproduce the figures. The
[Big Picture](https://github.com/robinbye/neuroengineering-simulations/wiki/Big-picture) explains how the papers fit together.

## Why it matters: beyond arms and eyes

The Riemannian Geometry Theory (RGT) uses one recipe: choose a space, give it a
metric, and find its geodesics. Nothing in that recipe is special to arms or
eyes. The authors suggest extending it to touch, hearing, speech and learning
in infancy.

**Robotics** is the closest neighbour. A robot also has a mass-inertia matrix.
When that matrix is used as the metric, geodesics are the robot's motions when
no gravity or other outside forces act on it. Roboticists already build on this:

* Klein, Jaquier, Meixner and Asfour ([2022](https://arxiv.org/abs/2208.01372))
  take up the geodesic synergy hypothesis of paper 1. They split recorded human
  arm movements into geodesic synergies, and found that these predict the arm's
  posture better than straight lines in joint space. They then transferred a
  waving movement to a humanoid robot. They note that the hypothesis had yet to
  be tested experimentally for the whole body.
* Jaquier and Asfour ([2022](https://arxiv.org/abs/2209.15539)) propose the same
  geometry for linking what a robot perceives to how it moves, and cite paper 3
  as an inspiration.
* [*Riemannian Manifolds in Robot Learning, Optimization, and Control*](https://github.com/Riemannian-Robotics/Book),
  a book edited by [Noémie Jaquier](https://njaquier.ch) and Leonel Rozo, covers
  the wider field. The preprint is free to download.

The [Big Picture](https://github.com/robinbye/neuroengineering-simulations/wiki/Big-Picture#how-it-generalises)
says more, and has a short function that finds geodesics for any metric.

## The figures

All the simulation figures, as redrawn by the Python code. The 2022 paper has no
simulations. It is included because it completes the series: it uses the theory
from the 2018 and 2021 papers to explain published experiments on afterimages,
and why objects seem to keep their size as their distance changes.

**[Turn the 3D figures yourself](https://robinbye.github.io/neuroengineering-simulations/)**: Figures 6 and 7 of the 2018 paper and
Figure 4 (c) of the 2021 paper can be turned and zoomed in the browser.

### Figure 6 of the 2015 paper (reproduced in Python)

![Four panels with curved grids of arm movements](src/python/output/hms2015_fig6.png)

Free-motion paths of a two-joint arm. The grid in (a, b) is square in the plane of the hand, and the grid in (c, d) is square in joint angles.

From Neilson, Neilson & Bye (2015), paper 1 above:
[doi:10.1016/j.humov.2015.08.010](https://doi.org/10.1016/j.humov.2015.08.010) · [wiki page](https://github.com/robinbye/neuroengineering-simulations/wiki/Paper-2015-Geodesic-synergies) · [script](src/python/figures/hms2015_fig6.py)

### Figure 5 of the 2018 paper (reproduced in Python)

![Four panels with lines, circles and spirals around the observer](src/python/output/vision2018_fig5.png)

Paths that look straight to an observer at (0, 0), starting 1 m away (a, c) and 5 m away (b, d).

From Neilson, Neilson & Bye (2018), paper 2 above:
[doi:10.3390/vision2040043](https://doi.org/10.3390/vision2040043) · [wiki page](https://github.com/robinbye/neuroengineering-simulations/wiki/Paper-2018-Visual-perception) · [script](src/python/figures/vision2018_fig5.py)

### Figure 6 of the 2018 paper (reproduced in Python)

![Two spheres made of great circles](src/python/output/vision2018_fig6.png)

Paths that start at right angles to the line of sight stay on a sphere around the observer.

From Neilson, Neilson & Bye (2018), paper 2 above:
[doi:10.3390/vision2040043](https://doi.org/10.3390/vision2040043) · [wiki page](https://github.com/robinbye/neuroengineering-simulations/wiki/Paper-2018-Visual-perception) · [script](src/python/figures/vision2018_fig6.py) · [turn it in 3D](https://robinbye.github.io/neuroengineering-simulations/#sphere)

### Figure 7 of the 2018 paper (reproduced in Python)

![A curved surface of paths next to part of a sphere](src/python/output/vision2018_fig7.png)

Paths that start in a plane tilted from the line of sight (a), compared with part of the sphere from Figure 6 (b).

From Neilson, Neilson & Bye (2018), paper 2 above:
[doi:10.3390/vision2040043](https://doi.org/10.3390/vision2040043) · [wiki page](https://github.com/robinbye/neuroengineering-simulations/wiki/Paper-2018-Visual-perception) · [script](src/python/figures/vision2018_fig7.py) · [turn it in 3D](https://robinbye.github.io/neuroengineering-simulations/#tilted)

### Figure 4 of the 2021 paper (reproduced in Python)

![The same grid in three different spaces](src/python/output/vision2021_fig4.png)

The same grid of arm movements in joint angles (a), as positions of the hand (b), and as the hand is seen by the eye (c).

From Neilson, Neilson & Bye (2021), paper 3 above:
[doi:10.3390/vision5020026](https://doi.org/10.3390/vision5020026) · [wiki page](https://github.com/robinbye/neuroengineering-simulations/wiki/Paper-2021-Synergy-selection) · [script](src/python/figures/vision2021_fig4.py) · [turn (c) in 3D](https://robinbye.github.io/neuroengineering-simulations/#arm)

## How well the Python version matches

All 98 automatic tests pass. The main ones compare the results with the original
Matlab curves and with the mathematics:

| What is compared | With what | Largest difference |
|---|---|---|
| Arm: every curve in Figure 6 (2015) and Figure 4 (2021) | the curves saved in Matlab | 2 × 10⁻¹³, which is rounding error |
| Visual space: every set of paths in Figures 5 to 7 (2018) | an exact formula for the equations | 0.00004 % |
| Visual space: five saved Matlab figures | the curves saved in Matlab | 0.04 % |

The 0.04 % comes from Matlab's own step-by-step solution, which was run with a
looser tolerance: the exact formula differs from the Matlab curves by the same
amount. Other tests check the arm's geometry, the conversions between coordinates, and
that the arm's kinetic energy becomes constant as the time step shrinks, as it
should on a geodesic.

The tests show that the Python code solves the same equations as the Matlab
programs. They do not test the theory itself.

## Contents

* **[Wiki](../../wiki)**: what each paper says, how the papers fit together, and
  how to reproduce the figures
* [`src/python`](src/python/README.md): the simulations in Python, with one
  script for each paper figure. Start here to run something
* [`docs`](docs): the web pages with the interactive 3D figures and the [scene with the puck and the ball](https://robinbye.github.io/neuroengineering-simulations/air-hockey/)
* [`src/threepp`](src/threepp/README.md): the 3D scene in C++, drawn with threepp, for
  the web page and as a desktop program
* [`src/matlab`](src/matlab/README.md): the original Matlab and Simulink programs
* [`Publications`](Publications/README.md): citations and links to the papers

## Licence

Copyright © Robin T. Bye. Licensed under the EUPL, version 1.2. See
[`LICENSE`](LICENSE).

The file `docs/vendor/plotly-gl3d.min.js` is [Plotly.js](https://plotly.com/javascript/),
Copyright Plotly, Inc., under the [MIT licence](docs/vendor/plotly-LICENSE.txt).

The file `docs/air-hockey/vendor/threepp-room.js` is built from [`src/threepp`](src/threepp/README.md)
and contains [threepp](https://github.com/markaren/threepp), Copyright Lars Ivar Hatledal and
threepp contributors, under the [MIT licence](docs/air-hockey/vendor/threepp-LICENSE.txt).

The images in `src/python/output/compare` contain published figures from *Vision*
by Neilson, Neilson and Bye, which are licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The papers are listed in
[`Publications`](Publications/README.md).
