"""Paths between two given hand positions, for many movements at once.

``arm.simulate`` starts from a posture and a velocity. To compare the theory
with recorded reaches we need the opposite: the geodesic that joins two known
postures. ``geodesic`` finds its starting velocity by Newton's method. Unlike
the Simulink model it does not hold the acceleration for 50 ms, so the kinetic
energy is constant along the path.

All arrays have the movement first: postures are (n, 2), paths (n, samples, 2).
"""

from __future__ import annotations

import numpy as np

from geodesics.arm import Arm


def joint_angles(arm: Arm, xy) -> np.ndarray:
    """Joint angles (elbow >= 0) for hand positions (..., 2); NaN if out of reach."""
    x, y = np.moveaxis(np.asarray(xy, float), -1, 0)
    c = (x**2 + y**2 - arm.l1**2 - arm.l2**2) / (2 * arm.l1 * arm.l2)
    elbow = np.arccos(np.where(np.abs(c) <= 1, c, np.nan))
    shoulder = np.arctan2(y, x) - np.arctan2(
        arm.l2 * np.sin(elbow), arm.l1 + arm.l2 * np.cos(elbow))
    return np.stack([shoulder, elbow], axis=-1)


def _acceleration(constants, elbow, v1, v2):
    """The same equations as ``Arm.acceleration``, for arrays."""
    i1, i3, i5 = constants
    c = np.cos(elbow)
    j11, j12 = i1 + i3 + 2 * i5 * c, i3 + i5 * c
    k = i5 * np.sin(elbow) / (j11 * i3 - j12**2)
    return (k * (j12 * v1**2 + 2 * i3 * v1 * v2 + i3 * v2**2),
            -k * (j11 * v1**2 + 2 * j12 * v1 * v2 + j12 * v2**2))


def shoot(arm: Arm, theta0, velocity0, steps: int = 40) -> np.ndarray:
    """Free motion for one unit of time (Runge-Kutta 4), (n, steps + 1, 2)."""
    constants = arm.inertia_constants
    y = np.concatenate([np.asarray(theta0, float), np.asarray(velocity0, float)], -1).T
    h = 1 / steps

    def f(y):
        return np.stack([y[2], y[3], *_acceleration(constants, y[1], y[2], y[3])])

    path = np.empty((steps + 1,) + y.shape)
    path[0] = y
    for i in range(steps):
        a = f(y)
        b = f(y + h / 2 * a)
        c = f(y + h / 2 * b)
        d = f(y + h * c)
        y = y + h / 6 * (a + 2 * b + 2 * c + d)
        path[i + 1] = y
    return np.moveaxis(path[:, :2], (0, 1, 2), (1, 2, 0))


def _aim(arm: Arm, start, end, v, steps: int):
    """Newton's method for the velocity that leads from ``start`` to ``end``."""
    eps = 1e-6
    for _ in range(12):
        miss = shoot(arm, start, v, steps)[:, -1] - end
        if np.nanmax(np.abs(miss), initial=0) < 1e-10:
            break
        (a, c), (b, d) = (((shoot(arm, start, v + eps * e, steps)[:, -1] - end - miss) / eps).T
                          for e in np.eye(2))
        v = v - np.stack([d * miss[:, 0] - b * miss[:, 1],
                          a * miss[:, 1] - c * miss[:, 0]], -1) / (a * d - b * c)[:, None]
    path = shoot(arm, start, v, steps)
    good = np.abs(path[:, -1] - end).max(-1) < 1e-6
    # Newton can land on a detour that swings the arm around; keep the direct one.
    good &= np.abs(np.diff(path, axis=1)).sum(1).max(-1) < 2 * np.pi
    return v, path, good


def geodesic(arm: Arm, start, end, steps: int = 40) -> np.ndarray:
    """Joint angles along the geodesic between postures ``start`` and ``end``.

    Returns (n, steps + 1, 2), equally spaced in time, so also in distance as the
    metric measures it. Movements that do not converge are NaN.
    """
    start, end = np.atleast_2d(start).astype(float), np.atleast_2d(end).astype(float)
    with np.errstate(all="ignore"):
        _, path, good = _aim(arm, start, end, end - start, steps)
        retry = np.flatnonzero(~good & np.isfinite(end - start).all(-1))
        if len(retry):  # approach the target in small steps
            a, whole = start[retry], (end - start)[retry]
            v, parts = whole / 20, 20
            for k in range(1, parts + 1):
                v, p, ok = _aim(arm, a, a + whole * k / parts, v, steps)
                v = v * (k + 1) / k
            path[retry], good[retry] = p, ok
    path[~good] = np.nan
    return path


def joint_line(start, end, steps: int = 40) -> np.ndarray:
    """Straight line in joint-angle space, (n, steps + 1, 2)."""
    s = np.linspace(0, 1, steps + 1)[None, :, None]
    start, end = np.atleast_2d(start), np.atleast_2d(end)
    return start[:, None] * (1 - s) + end[:, None] * s


def hand_line(start, end, samples: int = 101) -> np.ndarray:
    """Straight line of the hand, (n, samples, 2)."""
    return joint_line(start, end, samples - 1)


def even_spacing(paths, samples: int = 101) -> np.ndarray:
    """Resample paths (n, m, d) to points at equal distances along their length."""
    paths = np.asarray(paths, float)
    out = np.full((len(paths), samples, paths.shape[2]), np.nan)
    for i, p in enumerate(paths):
        p = p[np.isfinite(p).all(-1)]
        if len(p) < 2:
            continue
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        if s[-1] == 0:
            continue
        keep = np.r_[True, np.diff(s) > 0]
        u = np.linspace(0, s[-1], samples)
        out[i] = np.stack([np.interp(u, s[keep], x[keep]) for x in p.T], -1)
    return out
