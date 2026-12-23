*This repository is in honour of the late Peter D. Neilson and his wife Megan D. Neilson.*

# Riemannian geometry of movement and vision: simulations

Simulations of geodesics in arm movement and in perceived visual space, from
four papers by Peter D. Neilson, Megan D. Neilson and Robin T. Bye.

![Geodesic grid of a two-joint arm in the plane of the hand and in joint-angle space](src/python/output/hms2015_fig6.png)

> [!WARNING]
> The Python port and the wiki were made entirely by Claude, an AI model from
> Anthropic. They may contain mistakes. Where they differ from the published papers
> or the original Matlab programs, trust the originals.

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
[big picture](https://github.com/robinbye/neuroengineering-simulations/wiki/Big-picture) explains how the papers fit together.

## Contents

* **[Wiki](../../wiki)**: what each paper says, how the papers fit together, and
  how to reproduce the figures
* [`src/python`](src/python/README.md): the simulations in Python, with one
  script for each paper figure. Start here to run something
* [`src/matlab`](src/matlab/README.md): the original Matlab and Simulink programs
* [`Publications`](Publications/README.md): citations and links to the papers

## Licence

Copyright © Robin T. Bye. Licensed under the EUPL, version 1.2. See
[`LICENSE`](LICENSE).

The images in `src/python/output/compare` contain published figures from *Vision*
by Neilson, Neilson and Bye, which are licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The papers are listed in
[`Publications`](Publications/README.md).
