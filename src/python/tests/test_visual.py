import numpy as np
import pytest
from matlab_fig import axes_curves

from geodesics.visual import (
    cartesian_to_gaze, exact, fan, gaze_to_cartesian, simulate, tilt_to_gaze)

LEVEL_1M = (1.0, np.pi / 2, 0.0)
LEVEL_5M = (5.0, np.pi / 2, 0.0)
RAISED_5M = (5.0, np.pi / 2, np.pi / 4)


def relative_error(a, b):
    return (np.linalg.norm(a - b, axis=-1) / np.linalg.norm(b, axis=-1)).max()


def test_coordinates_round_trip():
    p = np.random.default_rng(0).normal(size=(50, 3))
    np.testing.assert_allclose(gaze_to_cartesian(cartesian_to_gaze(p)), p, atol=1e-14)


@pytest.mark.parametrize("coordinates", ["cartesian", "spherical"])
@pytest.mark.parametrize("start, velocities, duration", [
    (LEVEL_1M, fan("xy"), 3.4),  # Figure 5a, c
    (LEVEL_5M, fan("xy"), 17.0),  # Figure 5b, d
    (LEVEL_5M, fan("xz"), 17.0),  # Figure 6a
    (RAISED_5M, tilt_to_gaze(fan("xz"), RAISED_5M), 17.0),  # Figure 6b, 7b
    (RAISED_5M, fan("xz"), 8.5),  # Figure 7a
])
def test_simulation_matches_exact_solution(start, velocities, duration, coordinates):
    # Straight over the pole the spherical equations are singular
    if coordinates == "spherical" and start is RAISED_5M:
        velocities = np.delete(velocities, [9, 27], axis=0)
    a = simulate(start, velocities, duration, coordinates=coordinates)
    b = exact(start, velocities, duration)
    assert relative_error(a.xyz, b.xyz) < 1e-6


def test_geodesics_normal_to_gaze_stay_on_a_sphere():
    f = simulate(RAISED_5M, tilt_to_gaze(fan("xz"), RAISED_5M), 17.0)
    np.testing.assert_allclose(np.linalg.norm(f.xyz, axis=-1), 5.0, atol=1e-7)


def test_tilt_keeps_unit_length_and_is_normal_to_gaze():
    v = tilt_to_gaze(fan("xz"), RAISED_5M)
    np.testing.assert_allclose(np.linalg.norm(v, axis=1), 1.0)
    np.testing.assert_allclose(v @ gaze_to_cartesian(RAISED_5M), 0.0, atol=1e-14)


# The saved Matlab curves used ode23s with a relative tolerance of 1e-5, which
# leaves errors of up to about 5e-4 at the end of the longest curves.
@pytest.mark.parametrize("path, start, plane, duration", [
    ("Polar/plots/Fig5a_axisequal/PolarScriptSim3D_B1_3D_tf3_14_r1", LEVEL_1M, "xy", 3.14),
    ("Polar/plots/Fig5b_axisequal/PolarScriptSim3D_B1_3D_tf15_7_r5", LEVEL_5M, "xy", 15.7),
    ("Polar/plots/Fig6a_axisfov/PolarScriptSim3D_B2_3D_tf18_84_r5", LEVEL_5M, "xz", 18.84),
    ("Euclidean/plots/Fig5b_axisequal/CartesianScriptSim3D_B1_3D_tf15_7_r5",
     LEVEL_5M, "xy", 15.7),
    ("Euclidean/plots/Fig6b_or_7_axisequal/CartesianScriptSim3D_B2_3D_tf15_7_r5",
     RAISED_5M, "xz", 15.7),
])
def test_saved_matlab_curves(path, start, plane, duration):
    (saved,) = axes_curves(f"Vision2018/{path}.fig")
    saved = np.array(saved[::2])  # each curve is followed by its dots
    ours = simulate(start, fan(plane), duration, dt=0.1).xyz
    assert saved.shape == ours.shape
    assert relative_error(saved, ours) < 6e-4
