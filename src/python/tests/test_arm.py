import numpy as np
import pytest
from matlab_fig import axes_curves

from geodesics.arm import Arm, geodesic_grid, simulate
from geodesics.visual import cartesian_to_gaze

ARM = Arm()
START = ARM.joint_angles((0.0, 0.33))
EYE_TO_SHOULDER = np.array([0.21, 0.0, -0.18])


def curves(grid, view):
    """Curves in the order in which the Matlab scripts draw them."""
    return [view(p) for p in grid.axis] + [view(p) for pair in grid.lines for p in pair]


def assert_same(ours, matlab):
    assert len(ours) == len(matlab)
    for a, b in zip(ours, matlab):
        np.testing.assert_allclose(a, b, rtol=0, atol=1e-12)


def theta(p):
    return p.theta


def xy(p):
    return p.xy


def perceived(p):
    eye = np.column_stack([p.xy, np.zeros(len(p.xy))]) + EYE_TO_SHOULDER
    r, th, ph = cartesian_to_gaze(eye).T
    return np.column_stack([th, ph, np.log(r)])


def test_start_position_matches_2015_paper():
    np.testing.assert_allclose(START, [0.4152, 2.0757], atol=5e-5)


def test_joint_angles_invert_hand_position():
    for p in [(0.0, 0.33), (0.2, 0.3), (-0.3, 0.1)]:
        np.testing.assert_allclose(ARM.hand(ARM.joint_angles(p)), p, atol=1e-14)
    with pytest.raises(ValueError):
        ARM.joint_angles((1.0, 0.0))


def test_jacobian_matches_finite_difference():
    e = 1e-6
    num = np.column_stack([
        (ARM.hand(START + d) - ARM.hand(START - d)) / (2 * e) for d in np.eye(2) * e])
    np.testing.assert_allclose(ARM.jacobian(START), num, atol=1e-9)


def test_energy_is_constant_without_the_hold():
    """With ever finer sampling the path becomes an exact geodesic."""
    drift = []
    for dt in (0.01, 0.001):
        p = simulate(ARM, START, (0.5, 0.0), 1.0, hold=dt, dt=dt)
        e = [ARM.energy(a, b) for a, b in zip(p.theta, p.theta_dot)]
        drift.append(abs(e[-1] / e[0] - 1))
    assert drift[1] < 2e-4
    assert drift[1] == pytest.approx(drift[0] / 10, rel=0.1)


def test_every_curve_of_2015_figure_6():
    a, b, d, c = axes_curves("HMS2015/publication2015/2x2_100ms_abcd/gtg2x2_abcd.fig")
    v = np.linalg.inv(ARM.jacobian(START))
    hand = [geodesic_grid(ARM, START, v @ w, 1.5, turn="hand") for w in [(0, 0.2), (0.2, 0)]]
    joint = [geodesic_grid(ARM, START, w, T) for w, T in [((0.5, 0), 1.5), ((0, 0.5), 3.0)]]
    assert_same(curves(hand[0], xy) + curves(hand[1], xy), a)
    assert_same(curves(hand[0], theta) + curves(hand[1], theta), b)
    assert_same(curves(joint[0], theta) + curves(joint[1], theta), c)
    assert_same(curves(joint[0], xy) + curves(joint[1], xy), d)


def test_every_curve_of_2021_figure_4():
    a, c, b = axes_curves("Vision2021/figsFinal/fig4_3.fig")
    grids = [geodesic_grid(ARM, START, w, 1.0, published_2021_nodes=True)
             for w in [(0.5, 0), (0, 0.5)]]
    for view, saved in [(theta, a), (perceived, c), (xy, b)]:
        assert_same(curves(grids[0], view) + curves(grids[1], view), saved)


def test_centimetres_change_only_the_scale():
    cm = Arm.in_unit("cm")
    np.testing.assert_allclose(cm.joint_angles((0, 33)), START, atol=1e-14)
    p, q = (simulate(arm, START, (0.5, 0.2), 1.0) for arm in (ARM, cm))
    np.testing.assert_allclose(q.theta, p.theta, atol=1e-13)
    np.testing.assert_allclose(q.xy, 100 * p.xy, atol=1e-11)


def test_bad_sampling_is_rejected():
    for kw in [dict(hold=0.015), dict(hold=0.001)]:
        with pytest.raises(ValueError):
            simulate(ARM, START, (0.5, 0), 1.0, **kw)
    with pytest.raises(ValueError):
        simulate(ARM, START, (0.5, 0), 0.995)
