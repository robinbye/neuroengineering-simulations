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
    return times.map((t) => { // written out, because the page does this thousands of times a frame
      const far = r * Math.exp(growth * t);
      const [c, s] = [far * Math.cos(rate * t), far * Math.sin(rate * t)];
      return [c * u[0] + s * n[0], c * u[1] + s * n[1], c * u[2] + s * n[2]];
    });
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

  const PUCK_SPEED = 2; // m/s
  const REFERENCE = 1.5; // m, the distance that perceived size and speed are compared with

  /** A table `scale` times as long and wide as a small one, and its puck. */
  const table = (scale) => ({
    scale, halfWidth: 0.525 * scale, halfLength: 1.05 * scale, height: 0.8, puckRadius: 0.04 * scale,
  });

  /** Direction of the first stretch, and where the puck turns around. */
  function route(name, { scale, halfWidth, halfLength, puckRadius }) {
    const half = [halfWidth - puckRadius, halfLength - puckRadius];
    if (name === "towards") return { direction: [0, -1], half: [half[0], 0.84 * scale] };
    if (name === "across") return { direction: [1, 0], half };
    return { direction: [half[0], -2 * half[1]], half };
  }

  /** Position and sign of motion after travelling `d` back and forth from 0. */
  function bounce(d, half) {
    const s = ((d / half) % 4 + 4) % 4;
    if (s < 1) return [s * half, 1];
    if (s < 3) return [(2 - s) * half, -1];
    return [(s - 4) * half, 1];
  }

  /** Seconds until the puck repeats its path. */
  function period(name, size) {
    const { direction: [dx, dy], half } = route(name, size);
    const rate = PUCK_SPEED / Math.hypot(dx, dy);
    return dx ? 4 * half[0] / (rate * Math.abs(dx)) : 4 * half[1] / (rate * Math.abs(dy));
  }

  /** The puck on the table, measured from its middle, at time t (s). */
  function puck(name, t, size) {
    const { direction, half } = route(name, size);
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

  /**
   * The middle of the table seen from eyes `eyeHeight` above it. The observer
   * stands at the end, where the middle of the small table is 1.5 m from the eyes.
   */
  function tableCentre(eyeHeight, size) {
    const toEnd = Math.sqrt(1.5 ** 2 - eyeHeight ** 2) - table(1).halfLength;
    return [0, toEnd + size.halfLength, -eyeHeight];
  }

  return {
    add, scale, norm, dot, gaze, basis, fan, geodesic, perceivedLength, illusoryAcceleration,
    PUCK_SPEED, REFERENCE, table, period, puck, tableCentre,
  };
})();

if (typeof module !== "undefined") module.exports = Geometry;
