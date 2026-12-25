"""The arm that moves in three dimensions, against published formulas and the two-link arm."""

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from geodesics.arm import simulate
from geodesics.arm3d import Arm3D

ARM = Arm3D()


def biess_joints(q):
    """Elbow and hand for the angles of Biess et al. (2011), Appendix A."""
    theta, eta, zeta, phi = q
    (st, se, sz, sp), (ct, ce, cz, cp) = np.sin(q), np.cos(q)
    elbow = ARM.l1 * np.array([-st * se, st * ce, -ct])
    fore = np.array([-(ct * se * cz + ce * sz) * sp - st * se * cp,
                     (ct * ce * cz - se * sz) * sp + st * ce * cp,
                     st * cz * sp - ct * cp])
    return elbow, elbow + ARM.l2 * fore


def biess_metric(q):
    """The mass-inertia matrix printed there. Its moments of inertia are defined there too."""
    (st, _, sz, sp), (ct, _, cz, cp) = np.sin(q), np.cos(q)
    i1, i3, i5 = ARM.inertia_constants
    i2, i4 = ARM.i1_long, ARM.i2_long
    s2t = 2 * st * ct
    m = np.zeros((4, 4))
    m[0, 0] = i1 + 2 * i5 * cp + i3 * cz**2 + i3 * sz**2 * cp**2 + i4 * sz**2 * sp**2
    m[0, 1] = -((i5 + (i3 - i4) * cp) * ct + (-i3 + i4) * st * cz * sp) * sz * sp
    m[0, 2] = -(i5 + (i3 - i4) * cp) * sz * sp
    m[0, 3] = (i3 + i5 * cp) * cz
    m[1, 1] = (i1 * st**2 + (i2 + i3 * sp**2) * ct**2 + i4 * st**2 * cz**2 * sp**2
               + (i4 * ct**2 + i3 * st**2 * cz**2) * cp**2 + i5 * s2t * cz * sp
               + (2 * i5 * st**2 + (i3 - i4) * s2t * cz * sp) * cp + i3 * st**2 * sz**2)
    m[1, 2] = (i2 + i4 * cp**2 + i3 * sp**2) * ct + (i5 + (i3 - i4) * cp) * st * cz * sp
    m[1, 3] = (i3 + i5 * cp) * st * sz
    m[2, 2] = i2 + i4 * cp**2 + i3 * sp**2
    m[3, 3] = i3
    return m + np.triu(m, 1).T


def frame(q):
    elbow, hand = biess_joints(q)
    upper = elbow / ARM.l1
    fore = (hand - elbow) / ARM.l2
    bend = fore - (fore @ upper) * upper
    bend /= np.linalg.norm(bend)
    return np.column_stack([upper, bend, np.cross(upper, bend)])


def test_metric_is_that_of_biess_et_al():
    rng = np.random.default_rng(1)
    h = 1e-6
    for q in rng.uniform([0.3, -1, -1, 0.3], [2.5, 1, 1, 2.3], (20, 4)):
        turns = [Rotation.from_matrix(frame(q - h * e).T @ frame(q + h * e)).as_rotvec() / (2 * h) for e in np.eye(4)]
        change = np.vstack([np.transpose(turns), [0, 0, 0, 1]])
        np.testing.assert_allclose(change.T @ ARM.metric(q[3]) @ change, biess_metric(q), atol=1e-8)
        np.testing.assert_allclose(ARM.hand3d(frame(q), q[3]), biess_joints(q)[1], atol=1e-12)


def test_it_is_the_two_link_arm_in_a_plane():
    theta = ARM.joint_angles((0, 0.33))
    (r, phi, v), = ARM.geodesic(Rotation.from_rotvec([0, 0, theta[0]]).as_matrix(), theta[1], [0, 0, 0.5, 0.2])
    flat = simulate(ARM, theta, (0.5, 0.2), 1, hold=0.001, dt=0.001)
    np.testing.assert_allclose([np.arctan2(r[1, 0], r[0, 0]), phi], flat.theta[-1], atol=3e-4)
    np.testing.assert_allclose(v, [0, 0, *flat.theta_dot[-1]], atol=3e-4)
    np.testing.assert_allclose(r[:, 2], [0, 0, 1], atol=1e-12)


def test_free_motion_keeps_energy_and_angular_momentum():
    r, phi = ARM.posture((0.1, 0.4, -0.1), 0.4)
    moments = ARM.geodesic(r, phi, [1, -0.5, 0.8, 0.6], [0, 0.4, 1])
    np.testing.assert_allclose([ARM.length(p, v) for _, p, v in moments], ARM.length(phi, [1, -0.5, 0.8, 0.6]))
    turning = [a @ (ARM.metric(p) @ v)[:3] for a, p, v in moments]
    np.testing.assert_allclose(turning, np.tile(turning[0], (3, 1)), atol=1e-9)


@pytest.mark.parametrize("swivel", [-0.4, 0, 1.2])
def test_posture_and_jacobian(swivel):
    hand = np.array([0.15, 0.35, 0.1])
    r, phi = ARM.posture(hand, swivel)
    np.testing.assert_allclose(r.T @ r, np.eye(3), atol=1e-12)
    np.testing.assert_allclose(ARM.hand3d(r, phi), hand, atol=1e-12)
    h = 1e-6
    for i, column in enumerate(ARM.hand_jacobian(r, phi).T):
        w = h * np.eye(4)[i]
        there = [ARM.hand3d(r @ Rotation.from_rotvec(k * w[:3]).as_matrix(), phi + k * w[3]) for k in (-1, 1)]
        np.testing.assert_allclose((there[1] - there[0]) / (2 * h), column, atol=1e-8)


def test_positive_swivel_lifts_the_elbow_to_the_right():
    down, lifted = (ARM.elbow(ARM.posture((0, 0.45, 0), s)[0]) for s in (0, 0.8))
    assert down[0] == pytest.approx(0) and down[2] < 0
    assert lifted[0] > 0 and lifted[2] > down[2]


def test_connect_finds_the_shortest_way():
    start, end = ARM.posture((0.1, 0.4, -0.1), 0.4), ARM.posture((-0.2, 0.3, 0.2), 0.8)
    v = ARM.connect(*start, *end)
    (r, phi, _), = ARM.geodesic(*start, v)
    np.testing.assert_allclose(r, end[0], atol=1e-8)
    assert phi == pytest.approx(end[1])
    # A detour is longer: turn evenly from one posture to the other instead.
    turn = np.r_[Rotation.from_matrix(start[0].T @ end[0]).as_rotvec(), end[1] - start[1]]
    even = np.mean([ARM.length(start[1] + s * turn[3], turn) for s in np.linspace(0, 1, 101)])
    assert ARM.length(start[1], v) < even


def test_out_of_reach():
    with pytest.raises(ValueError, match="out of reach"):
        ARM.posture((0, 0.7, 0), 0)
