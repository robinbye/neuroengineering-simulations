"""The study in studies/next_step: its many arms at once must agree with the library's single arm."""

import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

STUDY = Path(__file__).parents[1] / "studies" / "next_step"
LENGTHS = 0.3, 0.25, 0.09


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(STUDY))
    import models
    yield models
    for name in ("models", "many_arms"):
        sys.modules.pop(name, None)


@pytest.fixture
def pair(study):
    rng = np.random.default_rng(0)
    qa, pa = Rotation.random(20, random_state=1).as_quat(), rng.uniform(0.5, 2, 20)
    qb = study.multiply(qa, study.turn(rng.normal(0, 0.15, (20, 3))))
    return (qa, pa), (qb, pa + rng.normal(0, 0.15, 20))


def test_every_model_passes_through_both_postures(study, pair):
    frame = Rotation.random(20, random_state=2)
    for model in study.MODELS:
        path = study.continued(model, study.arm_of(LENGTHS), LENGTHS, *pair, frame, [0, 1])
        for place, posture in zip(path, pair):
            np.testing.assert_allclose(place, study.places(*posture, LENGTHS), atol=1e-8)


def test_geodesic_goes_on_as_the_library_says(study, pair):
    (qa, pa), (qb, pb) = pair
    arm = study.arm_of(LENGTHS)
    path = study.continued("geodesic", arm, LENGTHS, *pair, None, [2])[0]
    for i in range(3):
        r = Rotation.from_quat(qa[i]).as_matrix()
        v = arm.connect(r, pa[i], Rotation.from_quat(qb[i]).as_matrix(), pb[i])
        (r2, phi, _), = arm.geodesic(r, pa[i], 2 * v)
        np.testing.assert_allclose(path[i, :3], arm.elbow(r2), atol=1e-7)
        np.testing.assert_allclose(path[i, 3:], LENGTHS[0] * r2[:, 0] + LENGTHS[1] * (np.cos(phi) * r2[:, 0] + np.sin(phi) * r2[:, 1]), atol=1e-7)
