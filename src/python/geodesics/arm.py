"""Geodesic trajectory generator (GTG) for a two-link arm.

Python port of the Simulink model ``gtg_hms2015.slx`` and the ``gtggrid_*.m``
scripts. A geodesic is the free motion of the arm: no muscle force, only the
inertial interaction between the upper arm and the forearm.

State: joint angles ``theta = (theta1, theta2)`` in rad (shoulder, elbow) and
their velocities ``theta_dot`` in rad/s. The shoulder is at the origin.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

#: How many of each length unit make one metre.
UNITS_PER_METRE = {"m": 1.0, "cm": 100.0}


@dataclass(frozen=True)
class Arm:
    """Arm parameters from Biess et al. (2011), in kg and ``unit``."""

    l1: float = 0.30  # length of upper arm
    l2: float = 0.345  # length of forearm
    m1: float = 2.52  # mass of upper arm (kg)
    m2: float = 2.07  # mass of forearm (kg)
    a1: float = 0.142  # shoulder to centre of mass of upper arm
    a2: float = 0.225  # elbow to centre of mass of forearm
    i1: float = 0.019  # moment of inertia of upper arm (kg unit^2)
    i2: float = 0.021  # moment of inertia of forearm (kg unit^2)
    unit: str = "m"

    @classmethod
    def in_unit(cls, unit: str) -> "Arm":
        """The same arm with lengths expressed in ``"m"`` or ``"cm"``."""
        s = UNITS_PER_METRE[unit]
        m = cls()
        return cls(
            l1=m.l1 * s, l2=m.l2 * s, m1=m.m1, m2=m.m2, a1=m.a1 * s, a2=m.a2 * s,
            i1=m.i1 * s**2, i2=m.i2 * s**2, unit=unit,
        )

    @property
    def scale(self) -> float:
        """Length units per metre."""
        return UNITS_PER_METRE[self.unit]

    @property
    def inertia_constants(self) -> tuple[float, float, float]:
        """I1, I3 and I5 of the papers."""
        return (
            self.i1 + self.m1 * self.a1**2 + self.m2 * self.l1**2,
            self.i2 + self.m2 * self.a2**2,
            self.m2 * self.l1 * self.a2,
        )

    def mass_inertia(self, theta) -> np.ndarray:
        """Mass-inertia matrix J(theta2), the kinetic-energy metric."""
        i1, i3, i5 = self.inertia_constants
        c = np.cos(theta[1])
        return np.array([[i1 + i3 + 2 * i5 * c, i3 + i5 * c], [i3 + i5 * c, i3]])

    def acceleration(self, theta, theta_dot) -> np.ndarray:
        """Acceleration geodesic spray vector f2, in rad/s^2."""
        (j11, j12), (_, j22) = self.mass_inertia(theta)
        v1, v2 = theta_dot
        k = self.inertia_constants[2] * np.sin(theta[1]) / (j11 * j22 - j12**2)
        return np.array([
            k * (j12 * v1**2 + 2 * j22 * v1 * v2 + j22 * v2**2),
            -k * (j11 * v1**2 + 2 * j12 * v1 * v2 + j12 * v2**2),
        ])

    def energy(self, theta, theta_dot) -> float:
        """Kinetic energy, constant along an exact geodesic."""
        v = np.asarray(theta_dot)
        return 0.5 * float(v @ self.mass_inertia(theta) @ v)

    def hand(self, theta) -> np.ndarray:
        """Hand position (x, y); ``theta`` may have shape (2,) or (n, 2)."""
        t1, t2 = np.moveaxis(np.asarray(theta), -1, 0)
        return np.stack([
            self.l1 * np.cos(t1) + self.l2 * np.cos(t1 + t2),
            self.l1 * np.sin(t1) + self.l2 * np.sin(t1 + t2),
        ], axis=-1)

    def jacobian(self, theta) -> np.ndarray:
        """Matrix A with hand velocity = A @ theta_dot."""
        t1, t12 = theta[0], theta[0] + theta[1]
        return np.array([
            [-self.l1 * np.sin(t1) - self.l2 * np.sin(t12), -self.l2 * np.sin(t12)],
            [self.l1 * np.cos(t1) + self.l2 * np.cos(t12), self.l2 * np.cos(t12)],
        ])

    def joint_angles(self, xy) -> np.ndarray:
        """Joint angles that put the hand at ``xy`` (elbow angle >= 0)."""
        x, y = xy
        l1, l2 = self.l1, self.l2
        d = np.hypot(x, y)
        if not abs(l1 - l2) <= d <= l1 + l2 or d == 0:
            raise ValueError(f"hand position {tuple(xy)} {self.unit} is out of reach")
        return np.array([
            np.arctan2(y, x) - np.arccos((d**2 + l1**2 - l2**2) / (2 * l1 * d)),
            np.pi - np.arccos((l1**2 + l2**2 - d**2) / (2 * l1 * l2)),
        ])


@dataclass(frozen=True)
class Path:
    """One simulated movement, one row per sample."""

    t: np.ndarray  # (n,)
    theta: np.ndarray  # (n, 2)
    theta_dot: np.ndarray  # (n, 2)
    xy: np.ndarray  # (n, 2)


def simulate(arm: Arm, theta0, theta_dot0, duration: float,
             hold: float = 0.05, dt: float = 0.01) -> Path:
    """Free motion of the arm from ``theta0`` with velocity ``theta_dot0``.

    The Simulink model samples the state every ``hold`` seconds and keeps the
    acceleration constant in between, to mimic 20 Hz bursting in the cortex.
    The published figures depend on this, so it is reproduced here. ``dt`` is
    the interval between saved samples. Between two samples the acceleration
    is constant, so each step is exact and no ODE solver is needed.
    """
    n, every = round(duration / dt), round(hold / dt)
    if every < 1 or not np.isclose(every * dt, hold):
        raise ValueError("hold must be a whole multiple of dt")
    if not np.isclose(n * dt, duration):
        raise ValueError("duration must be a whole multiple of dt")
    theta = np.empty((n + 1, 2))
    velocity = np.empty((n + 1, 2))
    theta[0], velocity[0] = theta0, theta_dot0
    for i in range(n):
        if i % every == 0:
            f = arm.acceleration(theta[i], velocity[i])
        theta[i + 1] = theta[i] + velocity[i] * dt + f * dt**2 / 2
        velocity[i + 1] = velocity[i] + f * dt
    return Path(np.arange(n + 1) * dt, theta, velocity, arm.hand(theta))


@dataclass(frozen=True)
class Grid:
    """A geodesic axis and the grid lines that cross it."""

    axis: tuple[Path, Path]  # forwards and backwards from the centre
    nodes: np.ndarray  # (m, 2) joint angles where grid lines cross the axis
    lines: list[tuple[Path, Path]]  # one pair of half-lines per node


def geodesic_grid(arm: Arm, theta0, theta_dot0, duration: float,
                  turn: str = "joint", spacing: int = 10,
                  published_2021_nodes: bool = False) -> Grid:
    """Axis through ``theta0`` plus grid lines every ``spacing`` samples.

    At each node the velocity along the axis is turned by 90 degrees to start
    the grid line, either in joint-angle space (``turn="joint"``) or in the
    plane of the hand (``turn="hand"``).

    ``published_2021_nodes`` reproduces the node positions of the 2021 Figure
    4. An indexing slip in ``Vision2021/gtggrid_theta*.m`` starts the grid lines
    on the backward half at 90, 190, ... ms instead of 100, 200, ... ms.
    """
    if turn not in ("joint", "hand"):
        raise ValueError('turn must be "joint" or "hand"')
    v0 = np.asarray(theta_dot0, float)
    axis = (simulate(arm, theta0, v0, duration), simulate(arm, theta0, -v0, duration))
    n = len(axis[0].t)
    starts = [(axis[0], i) for i in range(0, n, spacing)]
    first = spacing - 1 if published_2021_nodes else 0
    starts += [(axis[1], i) for i in range(first, n, spacing)]

    nodes, lines = [], []
    for path, i in starts:
        theta, v = path.theta[i], path.theta_dot[i]
        if turn == "joint":
            w = np.array([-v[1], v[0]])
        else:
            a = arm.jacobian(theta)
            vx, vy = a @ v
            w = np.linalg.solve(a, [-vy, vx])
        nodes.append(theta)
        lines.append((simulate(arm, theta, w, duration), simulate(arm, theta, -w, duration)))
    return Grid(axis, np.array(nodes), lines)
