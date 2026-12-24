// The geometry of perceived visual space (Neilson, Neilson & Bye, 2018), and the
// puck's path. No drawing here. The first part is the same mathematics as
// src/python/geodesics/visual.py, and src/python/tests/test_air_hockey.py checks it.
//
// The egocentre (the point between the eyes that we seem to see from) is the
// origin: x to the right, y straight ahead, z up, in metres.
"use strict";

const Geometry = (() => {
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const scale = (a, k) => a.map((v) => v * k);
  const add = (a, b) => a.map((v, i) => v + b[i]);
  const norm = (a) => Math.sqrt(dot(a, a));

  /** Distance r, azimuth theta and elevation phi of a point. */
  function gaze([x, y, z]) {
    return { r: Math.hypot(x, y, z), theta: Math.atan2(y, x), phi: Math.atan2(z, Math.hypot(x, y)) };
  }

  /** Unit vectors in the directions of increasing r, theta and phi. */
  function basis(point) {
    const { theta, phi } = gaze(point);
    const [ct, st, cp, sp] = [Math.cos(theta), Math.sin(theta), Math.cos(phi), Math.sin(phi)];
    return [[cp * ct, cp * st, sp], [-st, ct, 0], [-sp * ct, -sp * st, cp]];
  }

  /**
   * Unit starting velocities, 10 degrees apart, in a plane through `point`:
   * "normal" to the line of gaze (Figure 6), "vertical", the xz plane
   * (Figure 7a), or "table", the horizontal plane.
   */
  function fan(plane, point) {
    let across = [1, 0, 0];
    let up = [0, 0, 1];
    if (plane === "table") up = [0, 1, 0];
    if (plane === "normal") {
      const [, eTheta, ePhi] = basis(point);
      across = scale(eTheta, -1);
      up = ePhi;
    }
    return Array.from({ length: 36 }, (_, i) => {
      const a = i * Math.PI / 18;
      return add(scale(across, Math.cos(a)), scale(up, Math.sin(a)));
    });
  }

  /**
   * Points at the given times on the geodesic that leaves `point` with
   * `velocity`. The logarithm of the distance changes at a constant rate while
   * the direction moves along a great circle at a constant rate.
   */
  function geodesic(point, velocity, times) {
    const r = norm(point);
    const u = scale(point, 1 / r);
    const growth = dot(u, velocity) / r;
    const turn = add(scale(velocity, 1 / r), scale(u, -growth));
    const rate = norm(turn);
    const n = rate > 1e-14 ? scale(turn, 1 / rate) : [0, 0, 0];
    return times.map((t) => scale(
      add(scale(u, Math.cos(rate * t)), scale(n, Math.sin(rate * t))), r * Math.exp(growth * t)));
  }

  /** Length of a small step or a velocity at `point`, as perceived (Equation 7). */
  const perceivedLength = (point, vector) => norm(vector) / norm(point);

  /**
   * Acceleration that something seems to have although its real velocity is
   * constant: minus the geodesic spray (Equation 20), in Cartesian coordinates.
   */
  function illusoryAcceleration(point, velocity) {
    const toward = scale(point, dot(velocity, velocity));
    const along = scale(velocity, -2 * dot(point, velocity));
    return scale(add(toward, along), 1 / dot(point, point));
  }

  // --- The game. These values are our own choice, not from the paper. ---

  const TABLE = { halfWidth: 0.525, halfLength: 1.05, height: 0.8 };
  const PUCK_RADIUS = 0.04;
  const PUCK_SPEED = 2; // m/s
  const CENTRE_DISTANCE = 1.5; // from the egocentre to the middle of the table
  const HX = TABLE.halfWidth - PUCK_RADIUS;
  const HY = TABLE.halfLength - PUCK_RADIUS;

  // Direction of the first stretch, and where the puck turns around.
  const PATHS = {
    bank: { direction: [HX, -2 * HY], half: [HX, HY] },
    towards: { direction: [0, -1], half: [HX, 0.84] },
    across: { direction: [1, 0], half: [HX, HY] },
  };

  /** Position and sign of motion after travelling `d` back and forth from 0. */
  function bounce(d, half) {
    const s = ((d / half) % 4 + 4) % 4;
    if (s < 1) return [s * half, 1];
    if (s < 3) return [(2 - s) * half, -1];
    return [(s - 4) * half, 1];
  }

  /** Seconds until the puck repeats its path. */
  function period(name) {
    const { direction: [dx, dy], half } = PATHS[name];
    const rate = PUCK_SPEED / Math.hypot(dx, dy);
    return dx ? 4 * half[0] / (rate * Math.abs(dx)) : 4 * half[1] / (rate * Math.abs(dy));
  }

  /** The puck on the table, measured from its middle, at time t (s). */
  function puck(name, t) {
    const { direction, half } = PATHS[name];
    const rate = PUCK_SPEED / Math.hypot(...direction);
    const position = [0, 0];
    const velocity = [0, 0];
    direction.forEach((d, i) => {
      const [at, sign] = bounce(rate * Math.abs(d) * t, half[i]);
      position[i] = (d < 0 ? -at : at) + 0;
      velocity[i] = rate * d * sign;
    });
    return { position, velocity };
  }

  /** The middle of the table seen from eyes `eyeHeight` above it. */
  function tableCentre(eyeHeight) {
    return [0, Math.sqrt(CENTRE_DISTANCE ** 2 - eyeHeight ** 2), -eyeHeight];
  }

  return {
    add, scale, norm, dot, gaze, basis, fan, geodesic, perceivedLength, illusoryAcceleration,
    TABLE, PUCK_RADIUS, PUCK_SPEED, CENTRE_DISTANCE, PATHS, period, puck, tableCentre,
  };
})();

if (typeof module !== "undefined") module.exports = Geometry;
