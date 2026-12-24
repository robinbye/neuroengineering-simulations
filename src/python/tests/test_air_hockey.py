"""The air hockey page must use the same geometry as the Python model.

The page computes its curves in the browser, so these tests run its JavaScript
with Node.js. They are skipped where Node.js is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from geodesics.visual import cartesian_rhs, cartesian_to_gaze, fan, simulate, tilt_to_gaze

GEOMETRY = Path(__file__).resolve().parents[3] / "docs" / "air-hockey" / "geometry.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

# Straight ahead at 5 m and raised by 45 degrees, as in the paper, and three pucks
POINTS = [[0, 5, 0], [0, 5 / 2**0.5, 5 / 2**0.5],
          [0, 1.27, -0.8], [0.4, 0.3, -0.8], [-0.3, 2.2, 0]]


def run(expression):
    """Value of a JavaScript expression that uses the page's Geometry as G."""
    script = f"const G = require({json.dumps(str(GEOMETRY))});" \
             f"console.log(JSON.stringify({expression}))"
    done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, check=True)
    return np.array(json.loads(done.stdout), float)


@pytest.mark.parametrize("point", POINTS)
@pytest.mark.parametrize("plane", ["normal", "vertical", "table"])
def test_curves_match_the_python_simulation(point, plane):
    start = cartesian_to_gaze(point)
    velocities = {"normal": tilt_to_gaze(fan("xz"), start),
                  "vertical": fan("xz"), "table": fan("xy")}[plane]
    paths = simulate(start, velocities, duration=1.5 * start[0], dt=0.1)
    page = run(f"G.fan('{plane}', {point}).map(v => G.geodesic({point}, v, {paths.t.tolist()}))")
    np.testing.assert_allclose(page, paths.xyz, rtol=0, atol=1e-6)


def test_illusory_acceleration_is_minus_the_geodesic_acceleration():
    for point in POINTS:
        velocity = [0.7, -1.1, 0.3]
        page = run(f"G.illusoryAcceleration({point}, {velocity})")
        spray = cartesian_rhs(0, np.array(point + velocity, float))[3:]
        np.testing.assert_allclose(page, -spray, atol=1e-12)


@pytest.mark.parametrize("scale", [1, 2, 3])
@pytest.mark.parametrize("name", ["bank", "towards", "across"])
def test_puck_keeps_its_speed_and_stays_on_the_table(name, scale):
    period = float(run(f"G.period('{name}', G.table({scale}))"))
    steps = 2001
    states = run(f"Array.from({{length: {steps}}}, (_, i) => G.puck('{name}', {period} * i / {steps - 1}, G.table({scale})))"
                 ".map(s => [...s.position, ...s.velocity])")
    position, velocity = states[:, :2], states[:, 2:]
    np.testing.assert_allclose(np.linalg.norm(velocity, axis=1), 2)
    assert (abs(position) <= scale * (np.array([0.525, 1.05]) - 0.04) + 1e-9).all()
    np.testing.assert_allclose(position[0], position[-1], atol=1e-9)
    # Between bounces, the velocity is the rate of change of the position.
    moved = np.diff(position, axis=0) / (period / (steps - 1))
    same = (velocity[1:] == velocity[:-1]).all(axis=1)
    assert same.sum() > steps - 15
    np.testing.assert_allclose(moved[same], velocity[1:][same], atol=1e-6)


def test_middle_of_the_small_table_is_one_and_a_half_metres_away():
    for height in (0, 0.4, 0.8):
        assert np.linalg.norm(run(f"G.tableCentre({height}, G.table(1))")) == pytest.approx(1.5)
