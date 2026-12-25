# Geodesic simulations in Python

A Python version of the simulations in `src/matlab`. It needs neither Matlab
nor Simulink, and it recreates the simulation figures in the papers.

## Setup

You need Python 3.10 or newer. From this folder:

```
python3 -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -e ".[test]"
```

## Make the figures

| Figure | Command | Matlab original (in `src/matlab`) |
|---|---|---|
| Human Movement Science 2015, Figure 6 | `python figures/hms2015_fig6.py` | `HMS2015/gtggrid_hv.m` |
| Vision 2018, Figure 5 | `python figures/vision2018_fig5.py` | `Vision2018/fig5plot.m` |
| Vision 2018, Figure 6 | `python figures/vision2018_fig6.py` | `Vision2018/fig6plot.m` |
| Vision 2018, Figure 7 | `python figures/vision2018_fig7.py` | `Vision2018/fig7plotSC.m` |
| Vision 2021, Figure 4 | `python figures/vision2021_fig4.py` | `Vision2021/gtggrid_thetas.m` |
| The same in centimetres | `python figures/vision2021_fig4.py --unit cm` | `Vision2021/centimeters/` |

The [interactive 3D figures](https://robinbye.github.io/neuroengineering-simulations/) draw their curves from
`docs/figures.js`. To make that file again, run `python figures/interactive.py`.
To see the page on your own computer, open `docs/index.html` in a browser.
After changing any script in `docs`, run `python figures/web_versions.py`, so that browsers fetch the new one.

The page [Moving objects as we see them](https://robinbye.github.io/neuroengineering-simulations/air-hockey/) shows a moving
puck and how it looks to an observer, an arm that hits it, and an arm that catches a ball, with Figures 6 and 7 of the 2018 paper recomputed for each position of the
puck. It calculates everything in the browser: the geometry of vision is in `docs/air-hockey/geometry.js`, the arm in
`docs/air-hockey/arm.js`, a thrown ball in `docs/air-hockey/flight.js`, and the arm that catches it in `arm3d.js` and `catch.js` there. The tests compare them with `geodesics/visual.py`, `geodesics/arm.py` and `geodesics/arm3d.py`. Open `docs/air-hockey/index.html` to see it on your own computer.

The images go to `output/`. The images in `output/compare/` show the *Vision*
figures next to the published ones. To make those again, run
`python figures/compare.py`, which downloads the published figures (CC BY 4.0,
see [`Publications`](../../Publications/README.md)). The 2015 figure has no such image, because that paper is not open access.

## Compare with recorded movements

[`studies/recorded_reaches`](studies/recorded_reaches/README.md) tests whether recorded hand
paths of 44 people follow geodesics.

## Run the tests

```
pytest
```

The arm model is compared with every grid line stored in the saved Matlab
figures for 2015 and 2021. The visual-space model is compared with an exact
formula and with saved Matlab figures. The arm that moves in three dimensions is compared with the
formulas of Biess et al. (2011) and with the two-link arm. The web page is compared with these
models. Those tests need [Node.js](https://nodejs.org/) and are skipped without it.

## Use the models

```python
from geodesics.arm import Arm, simulate

arm = Arm.in_unit("cm")                 # or "m"
start = arm.joint_angles((0, 33))       # hand 33 cm in front of the shoulder
path = simulate(arm, start, (0.5, 0.0), duration=1.0)
print(path.xy[-1])                      # where the hand ends up, in cm
```

The arm in three dimensions can also find the movement between two postures:

```python
from geodesics.arm3d import Arm3D

arm = Arm3D()                                 # metres; x to the right, y ahead, z up
start = arm.posture((0.02, 0.27, -0.32), 0.2) # hand from the shoulder, and the elbow's lift (rad)
end = arm.posture((0.4, 0.2, 0.1), 0.3)
velocity = arm.connect(*start, *end)          # starting velocity of the geodesic that takes 1 s
print(arm.length(start[1], velocity))         # distance between the postures
```

* `geodesics/arm.py`: the two-link arm, single paths and geodesic grids
* `geodesics/arm3d.py`: an arm with three joint angles at the shoulder and one at the elbow
* `geodesics/visual.py`: geodesics in perceived visual space
* `geodesics/plotting.py`: drawing helpers for the figures

## Good to know

* **50 ms steps in the arm model.** The Simulink model updates the
  acceleration only every 50 ms. The Python version does the same by default,
  because the published figures depend on it. In the cases checked, this moved
  the hand by less than 1 mm after 1 s. Use a smaller `hold` in `simulate`
  to come closer to the true geodesic.
* **Grid spacing in the 2021 Figure 4.** The Matlab scripts start the grid
  lines on the backward half at 90, 190, ... ms instead of 100, 200, ... ms,
  because of an indexing slip. `published_2021_nodes=True` keeps this so that
  the figure matches the paper. Leave it out to get even spacing.
* **Starting velocities in the visual-space model.** They have unit length, as
  the 2018 paper says and as `simspherical.m` does. Some older Matlab scripts
  scale them differently.
* **Centimetre version.** No saved or published figure was found for it, so it is
  checked against the metre version. The Matlab scripts label its axes in m;
  the Python figure uses cm.
