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
from scipy.linalg import null_space
from scipy.spatial.transform import Rotation

from geodesics.arm import Arm
from geodesics.arm3d import Arm3D
from geodesics.visual import cartesian_rhs, cartesian_to_gaze, fan, simulate, tilt_to_gaze

GEOMETRY = Path(__file__).resolve().parents[3] / "docs" / "air-hockey" / "geometry.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

# Straight ahead at 5 m and raised by 45 degrees, as in the paper, and three pucks
POINTS = [[0, 5, 0], [0, 5 / 2**0.5, 5 / 2**0.5],
          [0, 1.27, -0.8], [0.4, 0.3, -0.8], [-0.3, 2.2, 0]]


def run(expression):
    """Value of a JavaScript expression that uses the page's own code.

    Its parts are Geometry as G, Arm as A, Flight as F, Arm3D as S and Catch as C.
    """
    script = f"const G = require({json.dumps(str(GEOMETRY))});" \
             f"const A = require({json.dumps(str(GEOMETRY.with_name('arm.js')))});" \
             f"const F = require({json.dumps(str(GEOMETRY.with_name('flight.js')))});" \
             f"const S = require({json.dumps(str(GEOMETRY.with_name('arm3d.js')))});" \
             f"const C = require({json.dumps(str(GEOMETRY.with_name('catch.js')))});" \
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


# --- The ball in the air ---

THROWS = [(name, distance) for name in ("lob", "fast", "past", "eyes", "short", "long") for distance in (6, 30)]


def throw(name, distance, steps=2001):
    """Times, positions and velocities of the page's ball."""
    end = float(run(f"F.duration('{name}', {distance})"))
    states = run(f"Array.from({{length: {steps}}}, (_, i) => F.ball('{name}', {end} * i / {steps - 1}, {distance}))"
                 ".map(s => [...s.position, ...s.velocity])")
    return np.linspace(0, end, steps), states[:, :3], states[:, 3:]


@pytest.mark.parametrize("name, distance", THROWS)
def test_ball_falls_freely_and_stays_above_the_floor(name, distance):
    t, position, velocity = throw(name, distance)
    np.testing.assert_allclose(np.gradient(velocity, t, axis=0), np.tile([0, 0, -9.81], (len(t), 1)), atol=1e-6)
    np.testing.assert_allclose(np.gradient(position, t, axis=0)[1:-1], velocity[1:-1], atol=1e-6)
    assert (position[:, 2] > -1.6).all() and (np.linalg.norm(position, axis=1) >= 0.5 - 1e-6).all()
    np.testing.assert_allclose(position[0], [0, distance, 0], atol=1e-9)


@pytest.mark.parametrize("name, distance", THROWS)
def test_seeming_acceleration_is_the_covariant_acceleration(name, distance):
    # In the angles and the logarithm of the distance, from the Python model's own
    # geodesic equation: the ball's acceleration minus that of a geodesic.
    _, position, velocity = throw(name, distance, 9)
    for p, v in zip(position, velocity):
        page = run(f"F.seemingAcceleration({p.tolist()}, {v.tolist()}, [0, 0, -9.81])")
        geodesic = cartesian_rhs(0, np.concatenate([p, v]))[3:]
        np.testing.assert_allclose(page, np.array([0, 0, -9.81]) - geodesic, atol=1e-9)
        extra = page - [0, 0, -9.81]
        assert np.linalg.norm(extra) == pytest.approx(v @ v / np.linalg.norm(p))


def test_gravity_cancels_for_a_ball_that_will_hit_the_eyes():
    distance = 6
    for angle in np.radians([20, 45, 70]):
        speed = np.sqrt(distance * 9.81 / np.sin(2 * angle))  # back at eye level at the eyes
        velocity = [0, float(-speed * np.cos(angle)), float(speed * np.sin(angle))]
        x, y, z = run(f"F.seemingAcceleration([0, {distance}, 0], {velocity}, [0, 0, -9.81])")
        assert abs(x) < 1e-9 and abs(z) < 1e-9
        assert y == pytest.approx(-9.81 / np.tan(2 * angle), abs=1e-9)
    # The page's throw at 45 degrees
    start = run("F.launch('eyes')")
    assert start[2] == pytest.approx(-start[1])
    np.testing.assert_allclose(run("F.seemingAcceleration(F.mouth(), F.launch('eyes'), [0, 0, -9.81])"), 0, atol=1e-9)


@pytest.mark.parametrize("distance", [6, 15, 30])
def test_seeming_acceleration_tells_early_where_the_ball_will_land(distance):
    # Sideways, in depth and upwards. At first, it is the share by which the throw is too
    # long or too short, times gravity, whatever the distance.
    for name, share in [("short", -0.3), ("eyes", 0), ("long", 0.3)]:
        first = run(f"F.seemingAcceleration(F.mouth({distance}), F.launch('{name}', {distance}), [0, 0, -9.81])")
        np.testing.assert_allclose(first, [0, 0, 9.81 * share], atol=1e-9)
    # And from further away, all of the flight looks the same, only slower.
    for part in (0.2, 0.5, 0.7):
        near, far = (run(f"(() => {{ const {{position, velocity}} = F.fly('long', {part * np.sqrt(d / 6)}, {d});"
                         " return F.seemingAcceleration(position, velocity, [0, 0, -9.81]); })()") for d in (6, distance))
        np.testing.assert_allclose(near, far, atol=1e-9)


# --- The arm that catches the ball ---

ARM3D = Arm3D()
START = ([0.1, 0.4, -0.1], 0.4)  # hand and swivel angle
OTHERS = [([-0.2, 0.3, 0.2], 0.8), ([0.43, 0.2, 0.05], 0.1), ([-0.29, 0.26, -0.47], 0.35)]


def rotation(quaternion):
    return Rotation.from_quat(quaternion).as_matrix()


@pytest.mark.parametrize("hand, swivel", [START, *OTHERS])
def test_catching_arm_has_the_same_postures(hand, swivel):
    r, phi = ARM3D.posture(hand, swivel)
    page = run(f"(p => [...S.axes(p.q).flat(), p.phi, ...S.joints(p).hand, ...S.joints(p).elbow, S.swivel(p)])(S.posture({hand}, {swivel}))")
    np.testing.assert_allclose(page, [*r.T.ravel(), phi, *hand, *ARM3D.elbow(r), swivel], atol=1e-12)
    np.testing.assert_allclose(run(f"S.jacobian(S.posture({hand}, {swivel}))"), ARM3D.hand_jacobian(r, phi), atol=1e-12)


def test_catching_arm_moves_freely_in_the_same_way():
    r, phi = ARM3D.posture(*START)
    v = [1, -0.5, 0.8, 0.6]
    np.testing.assert_allclose(run(f"S.freeAcceleration({phi}, {v})"), ARM3D.free_acceleration(phi, np.array(v)), atol=1e-12)
    (r1, phi1, v1), = ARM3D.geodesic(r, phi, v)
    page = run(f"(p => [...p.q, p.phi, ...p.velocity])(S.free(S.posture({START[0]}, {START[1]}), {v}))")
    np.testing.assert_allclose(rotation(page[:4]), r1, atol=1e-4)
    np.testing.assert_allclose(page[4:], [phi1, *v1], atol=1e-4)


@pytest.mark.parametrize("hand, swivel", OTHERS)
def test_catching_arm_finds_the_same_geodesics(hand, swivel):
    v = run(f"S.connect(S.posture({START[0]}, {START[1]}), S.posture({hand}, {swivel}))")
    np.testing.assert_allclose(v, ARM3D.connect(*ARM3D.posture(*START), *ARM3D.posture(hand, swivel)), atol=2e-4)


@pytest.mark.parametrize("name", ["high", "chest", "eyes", "wide", "low"])
def test_player_who_knows_gravity_catches_and_others_do_not(name):
    caught = "[true, false].map(corrects => C.attempt('%s', { corrects, expects: '%s' }).caught !== null)"
    assert run(caught % (name, "real")).all()
    assert not run(caught % (name, "straight")).any()
    assert not run(caught % (name, "looks")).any()


def test_hand_waits_behind_the_ball_at_the_catch():
    hand, ball, velocity = run("(a => [S.joints(a.arm(a.caught)).hand.map((v, i) => v + C.SHOULDER[i]),"
                               " a.ball(a.caught).position, a.ball(a.caught).velocity])(C.attempt('wide'))")
    behind = ball + (0.0335 + 0.03) * velocity / np.linalg.norm(velocity)
    np.testing.assert_allclose(hand, behind, atol=0.02)


@pytest.mark.parametrize("name", ["high", "eyes", "wide"])
def test_posture_of_the_catch_takes_the_least_effort(name):
    # The shortest way to a set of postures meets it at a right angle, measured in the
    # metric. The set is here the postures that differ only in the swivel of the elbow.
    # (In the two throws to the left, the chest is in the way of that posture.)
    plan = run(f"(p => [...p.goal.q, p.goal.phi, ...p.x])(C.attempt('{name}', {{ corrects: false }}).plans[0])")
    q, phi, x = plan[:4], plan[4], plan[5:]
    swing = null_space(ARM3D.hand_jacobian(rotation(q), phi))[:, 0]
    metric = ARM3D.metric(phi)
    cosine = x @ metric @ swing / np.sqrt((x @ metric @ x) * (swing @ metric @ swing))
    assert abs(cosine) < 0.02


def test_ball_pushes_the_hand_as_momentum_demands():
    hand, swivel = OTHERS[0]
    r, phi = ARM3D.posture(hand, swivel)
    jacobian, metric = ARM3D.hand_jacobian(r, phi), ARM3D.metric(phi)
    before, ball, mass = np.array([0.3, -0.2, 0.5, 0.1]), np.array([0.5, -6, -2]), 0.43
    after = run(f"C.impact({{ ...S.posture({hand}, {swivel}), velocity: {before.tolist()} }}, {ball.tolist()}, {mass})")
    np.testing.assert_allclose(metric @ (after - before), jacobian.T @ (mass * (ball - jacobian @ after)), atol=1e-12)


def test_corrections_make_up_for_errors_in_what_is_seen():
    count = ("[true, false].map(corrects => ['wide', 'low'].flatMap(name => Array.from({ length: 12 }, (_, i) =>"
             " C.attempt(name, { corrects, error: 0.01, seed: i + 1 }).caught !== null)).filter(Boolean).length)")
    corrected, single = run(count)
    assert corrected >= 16 and single <= 8


def test_the_player_makes_the_best_of_all_looks():
    """The same estimate as weighted least squares with the errors' true covariance."""
    error, depth, now = 0.005, 0.03, 4
    values = run(f"""[...Array({now + 1}).keys()].flatMap(i => F.fly("wide", i * C.INTERVAL).position).concat((() => {{
      const s = C.sight(t => F.fly("wide", t), {error}, {depth}, 7)({now}), b = F.fly("wide", {now} * C.INTERVAL);
      return [...s.position.map((v, i) => v - b.position[i]), ...s.velocity.map((v, i) => v - b.velocity[i])]; }})())""")
    at, found = values[:-6].reshape(-1, 3), values[-6:]
    draws = run(f"""(() => {{ const r = C.randomiser(7); return Array.from({{ length: {3 * (now + 1)} }}, () => r()); }})()""").reshape(-1, 3)
    rows, seen = [], []
    for i, (p, z) in enumerate(zip(at, draws)):
        r = np.linalg.norm(p)
        along = np.outer(p, p) / r**2
        size = r * (error * (np.eye(3) - along) + depth * along)
        ago = 0.1 * (i - now)
        rows.append(np.linalg.solve(size, np.hstack([np.eye(3), ago * np.eye(3)])))
        seen.append(z)
    best = np.linalg.lstsq(np.vstack(rows), np.concatenate(seen), rcond=None)[0]
    np.testing.assert_allclose(found, best, rtol=0, atol=1e-9)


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


PRINT_CATCH = """
#include "ball.hpp"
#include <cstdio>
using namespace motion;
template<class P> void show(const P& p) { for (double v : p) std::printf("%.17g\\n", v); }
int main() {
    for (const auto name : {Throw::Lob, Throw::Fast, Throw::Eyes, Throw::Past, Throw::Short, Throw::Long})
        for (const double distance : {6., 30.}) for (double t = 0; t < 2.6; t += 0.21) {
            const Ball now = ball(name, t, distance);
            show(now.position); show(now.velocity); show(seemingAcceleration(now.position, now.velocity, {0, 0, -gravity}));
        }
    const std::array<Attempt, 7> attempts{{
        {Throw::High}, {Throw::Low, Foresees::Real, true, 0.11}, {Throw::Eyes, Foresees::Real, true, 0.0335, 0.01, 0.01, 3},
        {Throw::Chest, Foresees::Real, false, 0.0335, 0.01, 0.04, 2}, {Throw::Wide, Foresees::Straight}, {Throw::High, Foresees::Looks},
        {Throw::Wide, Foresees::Real, true, 0.0335, 0.005, 0.02, 5}}};
    for (const auto& choices : attempts) {
        const Catch c(choices);
        show(Vec4{double(c.plans.size()), c.caught.value_or(-1), c.end, c.closest});
        for (const auto& p : c.plans) { show(Vec3{p.from, p.time, p.swivel}); show(c.belief(p, p.from + 0.1)); }
        for (double t = 0.0005; t < c.duration; t += 0.05) {
            const auto [elbow, hand] = joints(c.arm(t));
            show(elbow); show(hand); show(c.palm(t)); show(c.ball(t).position);
        }
    }
}
"""

PAGE_CATCH = """(() => {
  const out = [];
  for (const name of ["lob", "fast", "eyes", "past", "short", "long"]) for (const distance of [6, 30]) for (let t = 0; t < 2.6; t += 0.21) {
    const { position, velocity } = F.ball(name, t, distance);
    out.push(position, velocity, F.seemingAcceleration(position, velocity, [0, 0, -F.GRAVITY]));
  }
  const attempts = [
    ["high", {}], ["low", { radius: 0.11 }], ["eyes", { error: 0.01, seed: 3 }], ["chest", { corrects: false, error: 0.01, depth: 0.04, seed: 2 }],
    ["wide", { expects: "straight" }], ["high", { expects: "looks" }], ["wide", { error: 0.005, depth: 0.02, seed: 5 }],
  ];
  for (const [name, choices] of attempts) {
    const c = C.attempt(name, choices);
    out.push([c.plans.length, c.caught ?? -1, c.end, c.closest.gap]);
    for (const p of c.plans) out.push([p.from, p.time, p.swivel], c.belief(p, p.from + 0.1));
    for (let t = 0.0005; t < c.duration; t += 0.05) {
      const { elbow, hand } = S.joints(c.arm(t));
      out.push(elbow, hand, c.palm(t), c.ball(t).position);
    }
  }
  return out.flat();
})()"""


@pytest.mark.skipif(COMPILER is None, reason="needs a C++ compiler")
def test_desktop_program_catches_as_the_page_does(tmp_path):
    source, program = tmp_path / "print_catch.cpp", tmp_path / "print_catch"
    source.write_text(PRINT_CATCH)
    subprocess.run([COMPILER, "-std=c++20", "-O1", f"-I{MOTION}", source, MOTION / "motion.cpp", MOTION / "ball.cpp", "-o", program], check=True)
    printed = subprocess.run([program], capture_output=True, text=True, check=True).stdout
    np.testing.assert_allclose(np.array(printed.split(), float), run(PAGE_CATCH), rtol=0, atol=1e-5)
