"""The boundary-value geodesics of ``geodesics.reach``."""

import numpy as np
import pytest

from geodesics.arm import Arm, simulate
from geodesics.reach import even_spacing, geodesic, hand_line, joint_angles, joint_line

ARM = Arm()
START = np.array([[0.0, 0.33], [0.1, 0.40], [-0.2, 0.45]])
END = np.array([[0.2, 0.45], [-0.15, 0.35], [0.25, 0.25]])


def energy(arm, path):
    v = np.gradient(path, axis=0, edge_order=2)
    return np.array([arm.energy(q, w) for q, w in zip(path, v)])


def test_joint_angles_agree_with_the_single_version():
    expected = [ARM.joint_angles(p) for p in START]
    np.testing.assert_allclose(joint_angles(ARM, START), expected, atol=1e-12)
    assert np.isnan(joint_angles(ARM, [[2.0, 0.0]])).all()


def test_geodesic_joins_the_two_postures_at_constant_energy():
    a, b = joint_angles(ARM, START), joint_angles(ARM, END)
    paths = geodesic(ARM, a, b, steps=400)
    np.testing.assert_allclose(paths[:, 0], a, atol=1e-12)
    np.testing.assert_allclose(paths[:, -1], b, atol=1e-8)
    for p in paths:
        e = energy(ARM, p)[2:-2]
        assert np.ptp(e) / e.mean() < 1e-3


def test_geodesic_is_what_the_simulation_gives():
    q, v = ARM.joint_angles((0, 0.33)), np.array([0.5, -0.4])
    sim = simulate(ARM, q, v, 1.0, hold=0.0005, dt=0.0005)
    path = geodesic(ARM, q, sim.theta[-1], steps=20)[0]
    np.testing.assert_allclose(path, sim.theta[::100], atol=2e-4)


def test_same_path_both_ways():
    a, b = joint_angles(ARM, START), joint_angles(ARM, END)
    np.testing.assert_allclose(geodesic(ARM, a, b), geodesic(ARM, b, a)[:, ::-1], atol=1e-7)


def test_geodesic_costs_less_than_the_alternatives():
    a, b = joint_angles(ARM, START), joint_angles(ARM, END)
    hand = joint_angles(ARM, hand_line(START, END, 201))
    for g, j, h in zip(geodesic(ARM, a, b, 200), joint_line(a, b, 200), hand):
        length = [np.sqrt(energy(ARM, p)).sum() for p in (g, j, h)]
        assert length[0] < length[1] and length[0] < length[2]


def test_point_mass_gives_a_straight_hand_path():
    """All mass at the hand: the metric is flat and the geodesic is a hand line."""
    arm = Arm(m1=0, i1=0, i2=1e-9, m2=1.0, a2=Arm.l2)
    a, b = joint_angles(arm, START), joint_angles(arm, END)
    paths = arm.hand(geodesic(arm, a, b, steps=400))
    np.testing.assert_allclose(even_spacing(paths), hand_line(START, END), atol=1e-4)


def test_out_of_reach_is_nan():
    a = joint_angles(ARM, [[0, 0.33], [0, 0.33]])
    b = joint_angles(ARM, [[0.2, 0.4], [3.0, 0.0]])
    p = geodesic(ARM, a, b)
    assert np.isfinite(p[0]).all() and np.isnan(p[1]).all()


def test_even_spacing():
    t = np.linspace(0, 1, 50)[:, None] ** 2
    out = even_spacing([t * [3.0, 4.0]], 11)[0]
    np.testing.assert_allclose(np.linalg.norm(np.diff(out, axis=0), axis=1), 0.5)


if __name__ == "__main__":
    pytest.main([__file__])
