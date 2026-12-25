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
from scipy.integrate import solve_ivp

from geodesics.arm import Arm
from geodesics.visual import cartesian_rhs, cartesian_to_gaze, fan, simulate, tilt_to_gaze

GEOMETRY = Path(__file__).resolve().parents[3] / "docs" / "air-hockey" / "geometry.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

# Straight ahead at 5 m and raised by 45 degrees, as in the paper, and three pucks
POINTS = [[0, 5, 0], [0, 5 / 2**0.5, 5 / 2**0.5],
          [0, 1.27, -0.8], [0.4, 0.3, -0.8], [-0.3, 2.2, 0]]


def run(expression):
    """Value of a JavaScript expression that uses the page's Geometry as G and Arm as A."""
    script = f"const G = require({json.dumps(str(GEOMETRY))});" \
             f"const A = require({json.dumps(str(GEOMETRY.with_name('arm.js')))});" \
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


ARM = Arm()
REST = ARM.joint_angles((0.0, 0.33))
POSTURES = [ARM.joint_angles(p) for p in [(0.2, 0.45), (-0.25, 0.4), (0.3, 0.2)]]


def test_arm_moves_as_in_the_python_model():
    for velocity in [(0.5, 0.0), (0.0, 0.5), (-1.2, 2.0)]:
        def free_motion(t, s):
            return np.concatenate([s[2:], ARM.acceleration(s[:2], s[2:])])
        s = solve_ivp(free_motion, (0, 1), [*REST, *velocity], rtol=1e-11, atol=1e-12).y[:, -1]
        end = f"A.geodesic({REST.tolist()}, {list(velocity)}, 1, 100).at(-1)"
        np.testing.assert_allclose(run(f"[{end}.angles, {end}.velocity]").ravel(), s, atol=1e-6)


def test_arm_geometry_matches_the_python_model():
    for posture in POSTURES:
        a, v = posture.tolist(), [0.7, -0.4]
        np.testing.assert_allclose(run(f"A.hand({a})"), ARM.hand(posture), atol=1e-12)
        np.testing.assert_allclose(run(f"A.jointAngles(A.hand({a}))"), posture, atol=1e-12)
        np.testing.assert_allclose(run(f"A.handVelocity({a}, {v})"), ARM.jacobian(posture) @ v, atol=1e-12)
        assert run(f"A.length({a}, {v})") ** 2 / 2 == pytest.approx(ARM.energy(posture, v))


def test_planned_path_reaches_the_target_with_constant_energy():
    for posture in POSTURES:
        a, b = REST.tolist(), posture.tolist()
        path = f"A.geodesic({a}, A.connect({a}, {b}), 1, 100)"
        np.testing.assert_allclose(run(f"{path}.at(-1).angles"), posture, atol=1e-7)
        lengths = run(f"{path}.map(p => A.length(p.angles, p.velocity))")
        np.testing.assert_allclose(lengths, lengths[0], rtol=1e-6)


@pytest.mark.parametrize("scale", [1, 2, 3])
def test_player_scores_unless_misled_by_the_perceived_speed(scale):
    # [scored, hit by the arm at the planned moment, seconds too late]
    rounds = f"A.game(G.table({scale}), '%s').rounds.map(r => " \
             "[r.result === 'goal', Math.abs(r.struck - r.hitTime) < 0.005, r.expected - r.hitTime])"
    knows, looks = run(rounds % "real"), run(rounds % "looks")
    assert knows[:, :2].all() and (knows[:, 2] == 0).all()
    assert not looks[:, :2].any() and (looks[:, 2] > 0.3).all()


# --- The same movements in C++, for the desktop program ---

MOTION = Path(__file__).resolve().parents[2] / "threepp"
COMPILER = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")

PRINT_MOTION = """
#include "motion.hpp"
#include <cstdio>
using namespace motion;
template<class P> void show(const P& p) { for (double v : p) std::printf("%.17g\\n", v); }
int main() {
    for (const Vec3& point : {Vec3{0, 1.27, -0.8}, Vec3{0.4, 0.3, -0.8}}) {
        for (const auto plane : {Plane::Normal, Plane::Vertical})
            for (const auto& v : fan(plane, point)) show(geodesic(point, v, 1.3));
        show(illusoryAcceleration(point, {0.7, -1.1, 0}));
    }
    for (const auto path : {Path::Bank, Path::Towards, Path::Across})
        for (double t = 0; t < 5; t += 0.37) {
            const auto now = puck(path, t, table(2));
            show(now.position); show(now.velocity);
        }
    for (const auto expects : {Expects::Real, Expects::Looks})
        for (const auto& r : Game(table(1), expects).rounds) {
            show(Vec3{r.duration, r.hitTime, r.expected});
            show(Vec3{r.struck.value_or(-1), r.stopped.value_or(-1), double(r.goal)});
            show(r.plan[60]);
            for (double t = 0.0005; t < r.duration; t += 0.1) { show(r.at(t).position); show(r.anglesAt(t)); }
        }
}
"""

PAGE_MOTION = """(() => {
  const out = [];
  for (const point of [[0, 1.27, -0.8], [0.4, 0.3, -0.8]]) {
    for (const plane of ["normal", "vertical"]) for (const v of G.fan(plane, point)) out.push(G.geodesic(point, v, [1.3])[0]);
    out.push(G.illusoryAcceleration(point, [0.7, -1.1, 0]));
  }
  for (const path of ["bank", "towards", "across"]) for (let t = 0; t < 5; t += 0.37) {
    const now = G.puck(path, t, G.table(2));
    out.push(now.position, now.velocity);
  }
  for (const expects of ["real", "looks"]) for (const r of A.game(G.table(1), expects).rounds) {
    out.push([r.duration, r.hitTime, r.expected], [r.struck ?? -1, r.goalTime ?? -1, Number(r.result === "goal")], r.plan[60]);
    for (let t = 0.0005; t < r.duration; t += 0.1) out.push(r.at(t).position, r.anglesAt(t));
  }
  return out.flat();
})()"""


@pytest.mark.skipif(COMPILER is None, reason="no C++ compiler is installed")
def test_desktop_program_moves_as_the_page_does(tmp_path):
    source, program = tmp_path / "print_motion.cpp", tmp_path / "print_motion"
    source.write_text(PRINT_MOTION)
    subprocess.run([COMPILER, "-std=c++20", f"-I{MOTION}", source, MOTION / "motion.cpp", "-o", program], check=True)
    printed = subprocess.run([program], capture_output=True, text=True, check=True).stdout
    np.testing.assert_allclose(np.array(printed.split(), float), run(PAGE_MOTION), rtol=0, atol=1e-8)
