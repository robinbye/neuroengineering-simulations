"""Geodesics of 3D perceived visual space.

Python port of ``simspherical.m`` and ``simcartesian.m``. The egocentre is at
the origin. A point is given by Cartesian coordinates (x, y, z) or by gaze
coordinates (r, theta, phi): distance, azimuth and elevation, so that

    x = r cos(phi) cos(theta),  y = r cos(phi) sin(theta),  z = r sin(phi).

Perceived space has the metric (dx^2 + dy^2 + dz^2) / r^2. Distance is
foreshortened to ln(r) and directions become parallel lines.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp


def gaze_to_cartesian(gaze) -> np.ndarray:
    """(..., 3) array of (r, theta, phi) to (x, y, z)."""
    r, theta, phi = np.moveaxis(np.asarray(gaze, float), -1, 0)
    return np.stack([
        r * np.cos(phi) * np.cos(theta),
        r * np.cos(phi) * np.sin(theta),
        r * np.sin(phi),
    ], axis=-1)


def cartesian_to_gaze(xyz) -> np.ndarray:
    """(..., 3) array of (x, y, z) to (r, theta, phi)."""
    x, y, z = np.moveaxis(np.asarray(xyz, float), -1, 0)
    rho = np.hypot(x, y)
    return np.stack([np.hypot(rho, z), np.arctan2(y, x), np.arctan2(z, rho)], axis=-1)


def _gaze_basis(theta: float, phi: float) -> np.ndarray:
    """Rows: unit vectors in the directions of increasing r, theta, phi."""
    ct, st, cp, sp = np.cos(theta), np.sin(theta), np.cos(phi), np.sin(phi)
    return np.array([[cp * ct, cp * st, sp], [-st, ct, 0.0], [-sp * ct, -sp * st, cp]])


def fan(plane: str, step_deg: float = 10) -> np.ndarray:
    """Unit vectors every ``step_deg`` degrees in the "xy" or "xz" plane."""
    a = np.deg2rad(np.arange(0, 360, step_deg))
    zero = np.zeros_like(a)
    if plane == "xy":
        return np.stack([np.cos(a), np.sin(a), zero], axis=-1)
    if plane == "xz":
        return np.stack([np.cos(a), zero, np.sin(a)], axis=-1)
    raise ValueError('plane must be "xy" or "xz"')


def tilt_to_gaze(directions, start) -> np.ndarray:
    """Rotate directions so that the y axis points along the line of gaze.

    ``start`` is the initial point (r, theta, phi). Afterwards the "xz" fan
    lies in the plane normal to the line of gaze, as in Figure 6 of the paper.
    """
    basis = _gaze_basis(start[1], start[2])
    # x maps to decreasing theta, y to increasing r, z to increasing phi
    return np.asarray(directions) @ np.array([-basis[1], basis[0], basis[2]])


def spherical_rhs(t, s):
    """Geodesic equations in gaze coordinates."""
    r, _, phi, vr, vtheta, vphi = s
    return [vr, vtheta, vphi, vr**2 / r,
            2 * np.tan(phi) * vtheta * vphi,
            -np.cos(phi) * np.sin(phi) * vtheta**2]


def cartesian_rhs(t, s):
    """Geodesic equations in Cartesian coordinates."""
    p, v = s[:3], s[3:]
    return np.concatenate([v, (2 * (p @ v) * v - (v @ v) * p) / (p @ p)])


@dataclass(frozen=True)
class Fan:
    """A family of geodesics from one point."""

    t: np.ndarray  # (n,)
    xyz: np.ndarray  # (k, n, 3)
    velocity: np.ndarray  # (k, 3) initial velocities, Cartesian


def _times(duration, dt):
    # np.arange, like Matlab's t0:dt:tf, stops at the last whole step
    return np.arange(int(np.floor(duration / dt + 1e-9)) + 1) * dt


def simulate(start, velocities, duration: float, dt: float = 0.05,
             coordinates: str = "cartesian") -> Fan:
    """Integrate geodesics from ``start`` = (r, theta, phi).

    ``velocities`` are Cartesian, shape (k, 3), in m/s. Both choices of
    ``coordinates`` describe the same curves. "spherical" is singular for
    geodesics that pass straight above or below the egocentre, so "cartesian"
    is the default.
    """
    velocities = np.atleast_2d(np.asarray(velocities, float))
    t = _times(duration, dt)
    r, theta, phi = start
    out = []
    for v in velocities:
        if coordinates == "cartesian":
            rhs, s0 = cartesian_rhs, np.concatenate([gaze_to_cartesian(start), v])
        elif coordinates == "spherical":
            vr, vt, vp = _gaze_basis(theta, phi) @ v
            rhs, s0 = spherical_rhs, [r, theta, phi, vr, vt / (r * np.cos(phi)), vp / r]
        else:
            raise ValueError('coordinates must be "cartesian" or "spherical"')
        sol = solve_ivp(rhs, (0, t[-1]), s0, method="DOP853", t_eval=t,
                        rtol=1e-10, atol=1e-12)
        if not sol.success:
            raise RuntimeError(sol.message)
        xyz = sol.y[:3].T
        out.append(xyz if coordinates == "cartesian" else gaze_to_cartesian(xyz))
    return Fan(t, np.array(out), velocities)


def exact(start, velocities, duration: float, dt: float = 0.05) -> Fan:
    """Closed-form geodesics, used to check :func:`simulate`.

    ln(r) changes at a constant rate while the direction of gaze moves along a
    great circle at a constant rate.
    """
    velocities = np.atleast_2d(np.asarray(velocities, float))
    t = _times(duration, dt)
    p = gaze_to_cartesian(start)
    r = np.linalg.norm(p)
    u = p / r
    out = []
    for v in velocities:
        growth = (u @ v) / r
        turn = v / r - growth * u
        rate = np.linalg.norm(turn)
        n = turn / rate if rate > 1e-14 else np.zeros(3)
        direction = np.outer(np.cos(rate * t), u) + np.outer(np.sin(rate * t), n)
        out.append(r * np.exp(growth * t)[:, None] * direction)
    return Fan(t, np.array(out), velocities)
