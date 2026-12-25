"""An arm that moves in three dimensions: three rotations of the shoulder and one of the elbow.

The two-link arm in ``arm.py`` moves in a plane. This is the four-joint arm of
Biess, Flash & Liebermann (2011, Phys. Rev. E 83, 031927), the source of the
2015 and 2021 papers' arm. In any plane through the shoulder it is the same
two-link arm. A hand position leaves one choice open: how far the elbow is
turned around the line from the shoulder to the hand (the swivel angle).

Biess et al. describe the shoulder with three angles, which fail when the upper
arm hangs straight down. Here a posture is a rotation matrix ``r`` and the elbow
angle ``phi`` (0 when straight). The columns of ``r`` are the direction of the
upper arm, the direction in which the forearm bends, and the elbow's axis.
Velocities are ``(w1, w2, w3, phi_dot)``: the turning of the upper arm about
its own three axes, and the elbow's rate. The metric then depends only on ``phi``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp
from scipy.spatial.transform import Rotation

from .arm import Arm


@dataclass(frozen=True)
class Arm3D(Arm):
    """The arm's parameters. The last two are not in the papers.

    They are the segments' moments of inertia about their own length, estimated
    as those of cylinders with a radius of 4.5 cm and 3.5 cm.
    """

    i1_long: float = 0.0026  # upper arm (kg m^2)
    i2_long: float = 0.0013  # forearm (kg m^2)

    def _blocks(self, phi):
        """The metric's two blocks, for (w1, w2) and (w3, phi_dot), and their derivatives."""
        i1, i3, i5 = self.inertia_constants
        i4 = self.i2_long
        c, s = np.cos(phi), np.sin(phi)
        a12 = -s * (i5 + (i3 - i4) * c)
        d12 = -c * i5 - (i3 - i4) * (c * c - s * s)
        across = np.array([[self.i1_long + i3 * s * s + i4 * c * c, a12],
                           [a12, i1 + i3 * c * c + i4 * s * s + 2 * i5 * c]])
        d_across = np.array([[2 * (i3 - i4) * s * c, d12],
                             [d12, -2 * (i3 - i4) * s * c - 2 * i5 * s]])
        d_plane = -i5 * s * np.array([[2, 1], [1, 0]])
        return across, self.mass_inertia((0, phi)), d_across, d_plane

    def metric(self, phi) -> np.ndarray:
        """The 4 x 4 mass-inertia matrix. Twice the kinetic energy is v @ metric @ v."""
        across, plane, _, _ = self._blocks(phi)
        full = np.zeros((4, 4))
        full[:2, :2], full[2:, 2:] = across, plane
        return full

    def length(self, phi, v) -> float:
        """Length of a velocity in the kinetic-energy metric."""
        return float(np.sqrt(np.dot(v, self.metric(phi) @ v)))

    def free_acceleration(self, phi, v) -> np.ndarray:
        """Rate of change of ``v`` without muscle force and gravity: Euler's equations."""
        across, plane, d_across, d_plane = self._blocks(phi)
        w, rate = np.asarray(v[:3]), v[3]
        momentum = np.r_[across @ v[:2], plane[0] @ v[2:]]
        turning = np.cross(momentum, w)
        push = (v[:2] @ d_across @ v[:2] + v[2:] @ d_plane @ v[2:]) / 2
        return np.r_[
            np.linalg.solve(across, turning[:2] - rate * d_across @ v[:2]),
            np.linalg.solve(plane, np.r_[turning[2], push] - rate * d_plane @ v[2:]),
        ]

    def elbow(self, r) -> np.ndarray:
        """Position of the elbow, from the shoulder."""
        return self.l1 * r[:, 0]

    def hand3d(self, r, phi) -> np.ndarray:
        """Position of the hand, from the shoulder."""
        return self.l1 * r[:, 0] + self.l2 * (np.cos(phi) * r[:, 0] + np.sin(phi) * r[:, 1])

    def hand_jacobian(self, r, phi) -> np.ndarray:
        """Matrix that turns ``v`` into the velocity of the hand."""
        c, s = np.cos(phi), np.sin(phi)
        x, y = self.l1 + self.l2 * c, self.l2 * s
        return r @ np.array([[0, 0, -y, -y], [0, 0, x, self.l2 * c], [y, -x, 0, 0]])

    def posture(self, hand, swivel) -> tuple[np.ndarray, float]:
        """The posture that puts the hand at a point.

        With ``swivel`` 0 the elbow points straight down. A positive swivel lifts
        it to the right for an arm that points ahead (along y, with z up).
        """
        hand = np.asarray(hand, float)
        d = np.linalg.norm(hand)
        if not abs(self.l1 - self.l2) < d < self.l1 + self.l2:
            raise ValueError("out of reach")
        ahead = hand / d
        down = np.array([0, 0, -1]) + ahead[2] * ahead
        down /= np.linalg.norm(down)
        side = np.cross(ahead, -down)
        out = np.cos(swivel) * down + np.sin(swivel) * side
        cos_a = (d**2 + self.l1**2 - self.l2**2) / (2 * self.l1 * d)
        sin_a = np.sqrt(1 - cos_a**2)
        upper = cos_a * ahead + sin_a * out
        bend = sin_a * ahead - cos_a * out
        phi = np.pi - np.arccos((self.l1**2 + self.l2**2 - d**2) / (2 * self.l1 * self.l2))
        return np.column_stack([upper, bend, np.cross(upper, bend)]), phi

    def geodesic(self, r, phi, v, times=(1.0,)):
        """Free motion from a posture. Returns the postures and velocities at ``times``."""
        def rate(_, y):
            q, w = Rotation.from_quat(y[:4]), y[5:8]
            x, yy, z, s = q.as_quat()
            turn = 0.5 * np.array([s * w[0] + yy * w[2] - z * w[1], s * w[1] + z * w[0] - x * w[2],
                                   s * w[2] + x * w[1] - yy * w[0], -x * w[0] - yy * w[1] - z * w[2]])
            return np.r_[turn, y[8], self.free_acceleration(y[4], y[5:])]

        start = np.r_[Rotation.from_matrix(r).as_quat(), phi, v]
        times = np.asarray(times, float)
        done = solve_ivp(rate, (0, times[-1]), start, t_eval=times, rtol=1e-10, atol=1e-12)
        return [(Rotation.from_quat(y[:4]).as_matrix(), y[4], y[5:]) for y in done.y.T]

    def connect(self, r, phi, r_end, phi_end) -> np.ndarray:
        """Starting velocity of the geodesic that reaches the other posture after 1 s.

        Its length is the distance between the two postures. The other posture is
        approached in steps, so that the answer is the direct way and not a detour.
        """
        whole = np.r_[Rotation.from_matrix(r.T @ r_end).as_rotvec(), phi_end - phi]
        pieces = max(1, int(np.ceil(np.linalg.norm(whole) / 0.5)))
        v = whole / pieces
        for i in range(1, pieces + 1):
            part = whole * i / pieces
            goal = r @ Rotation.from_rotvec(part[:3]).as_matrix(), phi + part[3]
            if i > 1:
                v = v * i / (i - 1)
            v = self._aim(r, phi, *goal, v, 1e-9 if i == pieces else 1e-2)
        return v

    def _aim(self, r, phi, r_end, phi_end, v, exact) -> np.ndarray:
        """Newton's method for the starting velocity, from a guess."""
        def miss(v):
            (r1, phi1, _), = self.geodesic(r, phi, v)
            return np.r_[Rotation.from_matrix(r1.T @ r_end).as_rotvec(), phi_end - phi1]

        for _ in range(12):
            e = miss(v)
            if np.linalg.norm(e) < exact:
                return v
            step = 1e-5
            slope = np.column_stack([(miss(v + step * d) - e) / step for d in np.eye(4)])
            v = v - np.linalg.solve(slope, e)
        raise RuntimeError("no geodesic found")
