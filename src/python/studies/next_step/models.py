"""Four ways to continue a movement from one posture through a second one.

A posture is a quaternion ``q`` and the elbow's angle ``phi`` (0 when straight), as in
``geodesics/arm3d.py``: the rotation's columns are the direction of the upper arm, the direction
in which the forearm bends, and the elbow's axis. The room has y up.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).parents[2]))
from geodesics.arm3d import Arm3D  # noqa: E402

from many_arms import ManyArms, difference, multiply, turn  # noqa: E402

MODELS = "geodesic", "joint angles", "constant turning", "straight hand"


def arm_of(lengths, forearm=1.0):
    """Biess et al.'s arm scaled to a person. Mass hardly matters: only its distribution bends the path."""
    upper, fore, hand = lengths
    b, l2 = Arm3D(), fore + hand
    s1, s2 = upper / b.l1, l2 / b.l2
    return Arm3D(l1=upper, l2=l2, a1=b.a1 * s1, a2=b.a2 * s2, m2=b.m2 * forearm, i1=b.i1 * s1**2,
                 i2=b.i2 * s2**2 * forearm, i2_long=b.i2_long * forearm)


def posture(elbow, wrist):
    """Posture from the positions of elbow and wrist, seen from the shoulder."""
    upper = elbow / np.linalg.norm(elbow, axis=-1, keepdims=True)
    fore = wrist - elbow
    fore = fore / np.linalg.norm(fore, axis=-1, keepdims=True)
    along = (fore * upper).sum(-1, keepdims=True)
    bend = fore - along * upper
    size = np.linalg.norm(bend, axis=-1, keepdims=True)
    bend = bend / size
    r = np.stack([upper, bend, np.cross(upper, bend)], -1)
    return Rotation.from_matrix(r).as_quat(), np.arctan2(size, along)[..., 0]


def places(q, phi, lengths):
    """Elbow and wrist (six numbers) of a posture."""
    shape = q.shape[:-1]
    r = Rotation.from_quat(q.reshape(-1, 4)).as_matrix().reshape(*shape, 3, 3)
    elbow = lengths[0] * r[..., 0]
    fore = np.cos(phi)[..., None] * r[..., 0] + np.sin(phi)[..., None] * r[..., 1]
    return np.concatenate([elbow, elbow + lengths[1] * fore], -1)


def euler(q, frame, order):
    """Shoulder angles in the frame of the trunk, with the upper arm along -y as in the data's own code."""
    r = Rotation.from_quat(q).as_matrix()
    x, y = r[..., 2], -r[..., 0]
    return (frame.inv() * Rotation.from_matrix(np.stack([x, y, np.cross(x, y)], -1))).as_euler(order)


def from_euler(angles, frame, order):
    b = (frame * Rotation.from_euler(order, angles)).as_matrix()
    upper, axis = -b[..., 1], b[..., 0]
    return Rotation.from_matrix(np.stack([upper, np.cross(axis, upper), axis], -1)).as_quat()


def around(wrist, elbow):
    """Two directions across the line from shoulder to wrist, and the elbow's turn from the lower one."""
    ahead = wrist / np.linalg.norm(wrist, axis=-1, keepdims=True)
    down = np.array([0, -1.0, 0]) + ahead[..., 1:2] * ahead
    down = down / np.linalg.norm(down, axis=-1, keepdims=True)
    side = np.cross(ahead, down)
    return ahead, down, side, None if elbow is None else np.arctan2((elbow * side).sum(-1), (elbow * down).sum(-1))


def wrap(angle):
    return (angle + np.pi) % (2 * np.pi) - np.pi


def continued(model, arm, lengths, a, b, frame, scale, order="XZY"):
    """Elbow and wrist along a model's path: ``scale`` 0 is posture a, 1 is posture b. Axes: scale, arm, 6."""
    (qa, pa), (qb, pb) = a, b
    scale = np.asarray(scale, float)[:, None]
    n = len(pa)
    if model == "geodesic":
        many = ManyArms(arm)
        v = many.connect(qa, pa, qb, pb, pieces=1, rounds=8)
        q, phi = many.free(qa[None], pa[None], scale[..., None] * v)
    elif model == "constant turning":
        v = difference(qa, pa, qb, pb)[None] * scale[..., None]
        q, phi = multiply(np.broadcast_to(qa, (len(scale), n, 4)), turn(v[..., :3])), pa + v[..., 3]
    elif model == "joint angles":
        first = euler(qa, frame, order)
        rate = wrap(euler(qb, frame, order) - first)
        q = np.stack([from_euler(first + s * rate, frame, order) for s in scale[:, 0]])
        phi = pa + scale * (pb - pa)
    else:
        pa6, pb6 = places(qa, pa, lengths), places(qb, pb, lengths)
        wrist = pa6[:, 3:] + scale[..., None] * (pb6 - pa6)[:, 3:]
        first = around(pa6[:, 3:], pa6[:, :3])[3]
        swivel = first + scale * wrap(around(pb6[:, 3:], pb6[:, :3])[3] - first)
        upper, fore = lengths[:2]
        d = np.linalg.norm(wrist, axis=-1)
        ahead, down, side, _ = around(wrist, None)
        out = np.cos(swivel)[..., None] * down + np.sin(swivel)[..., None] * side
        cos = np.clip((d**2 + upper**2 - fore**2) / (2 * upper * d), -1, 1)[..., None]
        elbow = upper * (cos * ahead + np.sqrt(1 - cos**2) * out)
        reach = np.minimum(1, (upper + fore) / d)[..., None]
        return np.concatenate([elbow, wrist * reach], -1)
    return places(q, phi, lengths)


def nearest(path, scale, point):
    """The path's closest place to a point: its distance, its scale and the path's direction there."""
    start, step = path[:-1], np.diff(path, axis=0)
    part = np.clip(((point - start) * step).sum(-1) / np.maximum((step**2).sum(-1), 1e-18), 0, 1)
    gap = np.linalg.norm(point - start - part[..., None] * step, axis=-1)
    i = np.nanargmin(np.where(np.isnan(gap), np.inf, gap), axis=0)
    n = np.arange(len(i))
    direction = step[i, n] / np.maximum(np.linalg.norm(step[i, n], axis=-1, keepdims=True), 1e-18)
    return gap[i, n], np.asarray(scale)[i] + part[i, n] * np.diff(scale)[i], direction
