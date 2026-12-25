"""Checks of the comparison with recorded reaches; no recordings are needed."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "studies" / "recorded_reaches"))
import analyse as study  # noqa: E402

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
