"""Checks of the comparison with recorded reaches; no recordings are needed."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "studies" / "recorded_reaches"))
import analyse as study  # noqa: E402
import four_joints as joints  # noqa: E402

PAIR = [np.array([study.TARGETS[p[i]] for p in study.PAIRS]) for i in (0, 1)]


@pytest.mark.parametrize("truth", study.MODELS)
def test_a_follower_of_a_model_is_recognised(truth):
    """Someone who follows one model fits it exactly and the others less well."""
    path = study.predict(truth, study.PENDULUM, *PAIR, 60)
    errors = {m: study.error(path, study.predict(m, study.PENDULUM, *PAIR, 60)).mean()
              for m in study.MODELS}
    assert errors[truth] < 1e-9
    assert all(e > 1 for m, e in errors.items() if m != truth)


def test_gain_runs_from_straight_to_geodesic():
    straight = study.predict("hand line", study.PENDULUM, *PAIR)
    ideal = study.predict("geodesic", study.PENDULUM, *PAIR, 60)
    assert study.gain(straight, ideal) == pytest.approx(0, abs=1e-9)
    assert study.gain(ideal, ideal) == pytest.approx(1)
    # Half way between the two is half the gain.
    along = np.linspace(0, 1, 101)[None, :, None]
    base = ideal[:, :1] * (1 - along) + ideal[:, -1:] * along
    normal = np.stack([-(base[:, -1] - base[:, 0])[:, 1], (base[:, -1] - base[:, 0])[:, 0]], -1)
    half = base + 0.5 * study.sideways(ideal)[..., None] * normal[:, None]
    assert study.gain(half, ideal) == pytest.approx(0.5)


def test_metric_of_the_object_alone_gives_the_same_path(monkeypatch):
    """Two ways to find a geodesic agree: shooting, and minimising the energy."""
    weightless = study.Arm(m1=0, m2=0, i1=1e-9, i2=1e-9)
    monkeypatch.setattr(study, "HAND_ON_HANDLE", weightless)
    found = study.PendulumAndArm((-0.10, 0.60)).path(*study.TARGETS[:2])
    exact = study.predict("geodesic", study.PENDULUM, study.TARGETS[:1],
                          study.TARGETS[1:2], 60)
    assert study.error(study.even_spacing(found[None]), exact)[0] < 1


def test_minimum_jerk_progress():
    p = study.minimum_jerk()
    assert p[[0, 50, 100]] == pytest.approx([0, 0.5, 1], abs=1e-4)


# The four-joint arm of data set C.

def test_four_joint_geodesic_in_a_plane_matches_the_two_joint_arm():
    """Without sideways motion the four-joint arm is the arm of the 2015 paper."""
    start, end = np.array([[0.2, 1.0]]), np.array([[0.8, 1.5]])
    flat = study.Arm(l1=joints.UPPER, l2=joints.FORE, m1=joints.BODY.m1, m2=joints.BODY.m2,
                     a1=joints.BODY.a1, a2=joints.BODY.a2, i1=joints.BODY.i1, i2=joints.BODY.i2)
    expected = study.even_spacing(flat.hand(study.geodesic(flat, start, end, 100)))[0]
    a, b = (np.array([[0, 0, *q[0]]]) for q in (start, end))
    found = study.even_spacing(joints.hand(joints.geodesic(a, b, joints.BODY)))[0]
    # x of the plane points down and y ahead
    assert np.abs(found[:, 0]).max() < 1e-6
    assert np.abs(found[:, [2, 1]] * [-1, 1] - expected).max() < 1e-4


def test_axes_of_the_exoskeleton():
    """Right arm; right, ahead, up. Each angle moves the arm as the paper says."""
    quarter, whole = np.pi / 2, joints.UPPER + joints.FORE
    assert joints.hand([0, 0, 0, 0]) == pytest.approx([0, 0, -whole])  # hangs
    assert joints.hand([quarter, 0, 0, 0]) == pytest.approx([whole, 0, 0])  # lifted sideways
    assert joints.hand([0, 0, quarter, 0]) == pytest.approx([0, whole, 0])  # lifted ahead
    # hanging upper arm, elbow bent: the forearm points ahead, and turns inward
    assert joints.hand([0, 0, 0, quarter]) == pytest.approx([0, joints.FORE, -joints.UPPER])
    turned = joints.hand([0, quarter, 0, quarter])
    assert turned == pytest.approx([-joints.FORE, 0, -joints.UPPER])


def test_four_joint_geodesic_has_constant_energy_and_is_shorter():
    a, b = np.array([[0.05, 0.3, 0.1, 1.0]]), np.array([[0.1, 0.1, 0.8, 0.9]])
    path = joints.geodesic(a, b, joints.BODY)
    speed = np.linalg.norm(np.diff(joints.features(path, joints.BODY), axis=1), axis=-1)[0]
    line = np.diff(joints.features(joints.straight(a, b, 40), joints.BODY), axis=1)
    assert np.ptp(speed) < 0.01 * speed.mean()
    assert speed.sum() < np.linalg.norm(line, axis=-1).sum()


def test_features_have_the_energy_of_a_swinging_arm():
    """Straight arm turning about the shoulder: twice the energy is the total inertia."""
    b, h = joints.BODY, 1e-6
    q = np.array([[0, 0, -h, 0], [0, 0, h, 0]])
    speed = np.diff(joints.features(q, b), axis=0)[0] / (2 * h)
    inertia = b.i1 + b.m1 * b.a1**2 + b.i2 + b.m2 * (joints.UPPER + b.a2) ** 2
    assert speed @ speed == pytest.approx(inertia)
