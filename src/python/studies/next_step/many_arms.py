"""Distances between postures of the four-joint arm, for many pairs at once.

The same equations as ``geodesics/arm3d.py``, which treats one arm at a time. Rotations
are quaternions x, y, z, w in the last axis, and velocities are (w1, w2, w3, elbow's rate).
"""

from __future__ import annotations

import numpy as np

STEPS = 16


def multiply(a, b):
    v = a[..., 3:] * b[..., :3] + b[..., 3:] * a[..., :3] + np.cross(a[..., :3], b[..., :3])
    return np.concatenate([v, a[..., 3:] * b[..., 3:] - (a[..., :3] * b[..., :3]).sum(-1, keepdims=True)], -1)


def difference(q, phi, q_end, phi_end):
    """The turn from one posture to another, about the first one's axes, and the elbow's change."""
    d = multiply(q * [-1, -1, -1, 1], q_end)
    d = np.where(d[..., 3:] < 0, -d, d)
    s = np.linalg.norm(d[..., :3], axis=-1)
    k = np.where(s < 1e-12, 2.0, 2 * np.arctan2(s, d[..., 3]) / np.where(s < 1e-12, 1, s))
    return np.concatenate([k[..., None] * d[..., :3], (phi_end - phi)[..., None]], -1)


def turn(vector):
    """Quaternion of a rotation vector."""
    angle = np.linalg.norm(vector, axis=-1, keepdims=True)
    return np.concatenate([np.sinc(angle / (2 * np.pi)) / 2 * vector, np.cos(angle / 2)], -1)


class ManyArms:
    def __init__(self, arm):
        self.i1, self.i3, self.i5 = arm.inertia_constants
        self.i2, self.i4 = arm.i1_long, arm.i2_long

    def metric(self, phi):
        c, s = np.cos(phi), np.sin(phi)
        i1, i2, i3, i4, i5 = self.i1, self.i2, self.i3, self.i4, self.i5
        return (i2 + i3 * s * s + i4 * c * c, -s * (i5 + (i3 - i4) * c),
                i1 + i3 * c * c + i4 * s * s + 2 * i5 * c, i1 + i3 + 2 * i5 * c, i3 + i5 * c, i3)

    def squared_length(self, phi, v):
        a, b, c, d, e, f = self.metric(phi)
        w1, w2, w3, r = np.moveaxis(v, -1, 0)
        return a * w1**2 + 2 * b * w1 * w2 + c * w2**2 + d * w3**2 + 2 * e * w3 * r + f * r**2

    def acceleration(self, phi, v):
        """Euler's equations, as in Arm3D.free_acceleration."""
        a, b, d, e, f, g = self.metric(phi)
        w1, w2, w3, r = np.moveaxis(v, -1, 0)
        c, s = np.cos(phi), np.sin(phi)
        da = 2 * (self.i3 - self.i4) * s * c
        db = -c * self.i5 - (self.i3 - self.i4) * (c * c - s * s)
        dd = -da - 2 * self.i5 * s
        k = self.i5 * s
        m1, m2, m3 = a * w1 + b * w2, b * w1 + d * w2, e * w3 + f * r
        p1 = m2 * w3 - m3 * w2 - r * (da * w1 + db * w2)
        p2 = m3 * w1 - m1 * w3 - r * (db * w1 + dd * w2)
        p3 = m1 * w2 - m2 * w1 + r * k * (2 * w3 + r)
        p4 = (da * w1**2 + 2 * db * w1 * w2 + dd * w2**2) / 2 - k * (w3**2 + w3 * r) + r * k * w3
        one, two = a * d - b * b, e * g - f * f
        return np.stack([(d * p1 - b * p2) / one, (a * p2 - b * p1) / one,
                         (g * p3 - f * p4) / two, (e * p4 - f * p3) / two], -1)

    def free(self, q, phi, v):
        """Where free motion leads in 1 s."""
        def rate(q, phi, v):
            w = np.concatenate([v[..., :3], np.zeros_like(v[..., :1])], -1)
            return multiply(q, w) / 2, v[..., 3], self.acceleration(phi, v)

        q, phi, v = np.broadcast_to(q, v.shape), np.broadcast_to(phi, v.shape[:-1]), v
        h, state = 1 / STEPS, (q, phi, v)
        for _ in range(STEPS):
            k1 = rate(*state)
            k2 = rate(*(s + h / 2 * k for s, k in zip(state, k1)))
            k3 = rate(*(s + h / 2 * k for s, k in zip(state, k2)))
            k4 = rate(*(s + h * k for s, k in zip(state, k3)))
            state = tuple(s + h / 6 * (a + 2 * b + 2 * c + d) for s, a, b, c, d in zip(state, k1, k2, k3, k4))
        return state[0] / np.linalg.norm(state[0], axis=-1, keepdims=True), state[1]

    def connect(self, q, phi, q_end, phi_end, pieces=4, rounds=6):
        """Starting velocity of the geodesic to the other posture, approached in steps. NaN if not found."""
        whole = difference(q, phi, q_end, phi_end)
        v = whole / pieces
        for i in range(1, pieces + 1):
            part = whole * i / pieces
            goal = multiply(q, turn(part[..., :3])), phi + part[..., 3]
            v = v * i / max(1, i - 1)
            for _ in range(rounds if i == pieces else 2):
                miss = difference(*self.free(q, phi, v), *goal)
                if np.nanmax(np.abs(miss)) < 1e-9:
                    break
                beside = v + 1e-5 * np.eye(4)[:, None]
                slope = np.moveaxis((difference(*self.free(q, phi, beside), *goal) - miss) / 1e-5, 0, -1)
                v = v - np.linalg.solve(slope, miss[..., None])[..., 0]
        found = np.abs(difference(*self.free(q, phi, v), q_end, phi_end)).max(-1) < 1e-6
        return np.where(found[..., None], v, np.nan)
