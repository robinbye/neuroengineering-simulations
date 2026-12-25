// An arm that moves in three dimensions: three rotations of the shoulder and one of
// the elbow. No drawing here. It is the same model as src/python/geodesics/arm3d.py,
// which explains it, and src/python/tests/test_air_hockey.py compares the two.
//
// A posture is { q, phi }: q is the rotation of the upper arm as a quaternion
// [x, y, z, w], and phi the elbow angle, 0 when straight. A velocity is
// [w1, w2, w3, rate]: the turning about the upper arm's own three axes, and the
// elbow's rate. The shoulder is the origin, y points straight ahead and z up.
"use strict";

const Arm3D = (() => {
  const A = typeof module !== "undefined" ? require("./arm.js") : Arm;
  const { L1, L2 } = A;
  // Moments of inertia of the segments about their own length (kg m^2). They are not in
  // the papers: these are cylinders with a radius of 4.5 cm and 3.5 cm.
  const [I2, I4] = [0.0026, 0.0013];
  const [, along, I3] = A.inertia([0, Math.PI / 2]);
  const I5 = A.inertia([0, 0])[1] - along;
  const I1 = A.inertia([0, Math.PI / 2])[0] - I3;

  // --- Rotations ---

  const multiply = ([ax, ay, az, aw], [bx, by, bz, bw]) => [
    aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
    aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz,
  ];

  /** The columns of the rotation matrix: upper arm, bending direction, elbow's axis. */
  const axes = ([x, y, z, w]) => [
    [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)],
    [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)],
    [2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)],
  ];

  function fromAxes([a, b, c]) {
    const trace = a[0] + b[1] + c[2];
    let q;
    if (trace > 0) q = [b[2] - c[1], c[0] - a[2], a[1] - b[0], 1 + trace];
    else if (a[0] > b[1] && a[0] > c[2]) q = [1 + a[0] - b[1] - c[2], b[0] + a[1], c[0] + a[2], b[2] - c[1]];
    else if (b[1] > c[2]) q = [b[0] + a[1], 1 + b[1] - a[0] - c[2], c[1] + b[2], c[0] - a[2]];
    else q = [c[0] + a[2], c[1] + b[2], 1 + c[2] - a[0] - b[1], a[1] - b[0]];
    const n = Math.hypot(...q);
    return q.map((v) => v / n);
  }

  /** The turn from one posture to another, as a rotation about the first one's axes, and the elbow's change. */
  function difference(from, to) {
    const [x, y, z, w] = multiply([-from.q[0], -from.q[1], -from.q[2], from.q[3]], to.q);
    const s = Math.hypot(x, y, z);
    const k = s < 1e-12 ? 2 * Math.sign(w || 1) : 2 * Math.atan2(s * Math.sign(w || 1), Math.abs(w)) / s;
    return [k * x, k * y, k * z, to.phi - from.phi];
  }

  // --- The metric and free motion ---

  /** The mass-inertia matrix, whose other entries are 0: [J11, J12, J22, J33, J34, J44]. */
  function metric(phi) {
    const [c, s] = [Math.cos(phi), Math.sin(phi)];
    return [
      I2 + I3 * s * s + I4 * c * c, -s * (I5 + (I3 - I4) * c), I1 + I3 * c * c + I4 * s * s + 2 * I5 * c,
      I1 + I3 + 2 * I5 * c, I3 + I5 * c, I3,
    ];
  }

  function inner(phi, v, u) {
    const [a, b, c, d, e, f] = metric(phi);
    return v[0] * (a * u[0] + b * u[1]) + v[1] * (b * u[0] + c * u[1]) + v[2] * (d * u[2] + e * u[3]) + v[3] * (e * u[2] + f * u[3]);
  }
  /** Length of a velocity in the kinetic-energy metric. */
  const length = (phi, v) => Math.sqrt(inner(phi, v, v));

  /** Rate of change of the velocity without muscle force and gravity (Euler's equations). */
  function freeAcceleration(phi, [w1, w2, w3, rate]) {
    const [a, b, d, e, f, g] = metric(phi);
    const [c, s] = [Math.cos(phi), Math.sin(phi)];
    const da = 2 * (I3 - I4) * s * c;
    const db = -c * I5 - (I3 - I4) * (c * c - s * s);
    const dd = -da - 2 * I5 * s;
    const [m1, m2, m3] = [a * w1 + b * w2, b * w1 + d * w2, e * w3 + f * rate];
    const p1 = m2 * w3 - m3 * w2 - rate * (da * w1 + db * w2);
    const p2 = m3 * w1 - m1 * w3 - rate * (db * w1 + dd * w2);
    const p3 = m1 * w2 - m2 * w1 + rate * I5 * s * (2 * w3 + rate);
    const p4 = (da * w1 * w1 + 2 * db * w1 * w2 + dd * w2 * w2) / 2 - I5 * s * (w3 * w3 + w3 * rate) + rate * I5 * s * w3;
    const [one, two] = [a * d - b * b, e * g - f * f];
    return [(d * p1 - b * p2) / one, (a * p2 - b * p1) / one, (g * p3 - f * p4) / two, (e * p4 - f * p3) / two];
  }

  const STEPS = 12;

  /** Where free motion leads in 1 s from a posture, in Runge-Kutta steps, and the velocity there. */
  function free({ q, phi }, v, steps = STEPS) {
    const h = 1 / steps;
    const rate = ([x, y, z, w, p, a, b, c, d]) => [
      (w * a + y * c - z * b) / 2, (w * b + z * a - x * c) / 2, (w * c + x * b - y * a) / 2, -(x * a + y * b + z * c) / 2,
      d, ...freeAcceleration(p, [a, b, c, d]),
    ];
    const ahead = (s, k, f) => s.map((value, i) => value + f * k[i]);
    let s = [...q, phi, ...v];
    for (let i = 0; i < steps; i++) {
      const k1 = rate(s);
      const k2 = rate(ahead(s, k1, h / 2));
      const k3 = rate(ahead(s, k2, h / 2));
      const k4 = rate(ahead(s, k3, h));
      s = s.map((value, j) => value + h / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]));
    }
    const n = Math.hypot(s[0], s[1], s[2], s[3]);
    return { q: s.slice(0, 4).map((value) => value / n), phi: s[4], velocity: s.slice(5) };
  }

  /** Solves linear equations. The rows of `m` hold the coefficients and the right-hand side. */
  function solve(m) {
    const n = m.length;
    for (let i = 0; i < n; i++) {
      let best = i;
      for (let j = i + 1; j < n; j++) if (Math.abs(m[j][i]) > Math.abs(m[best][i])) best = j;
      [m[i], m[best]] = [m[best], m[i]];
      for (let j = 0; j < n; j++) {
        if (j === i) continue;
        const k = m[j][i] / m[i][i];
        for (let c = i; c <= n; c++) m[j][c] -= k * m[i][c];
      }
    }
    return m.map((row, i) => row[n] / row[i]);
  }

  /** Newton's method for the starting velocity, from a guess. Returns null if it fails. */
  function search(from, to, guess, exact) {
    const miss = (v) => difference(free(from, v), to);
    let v = guess;
    let e = miss(v);
    for (let i = 0; i < 8; i++) {
      const size = Math.hypot(...e);
      if (size < exact) return v;
      const slopes = [0, 1, 2, 3].map((j) => miss(v.map((value, k) => value + (k === j ? 1e-5 : 0))));
      const step = solve(e.map((value, row) => [...slopes.map((slope) => (slope[row] - value) / 1e-5), value]));
      // A full step can lead away from the answer.
      let share = 1;
      let [next, left] = [v, e];
      do {
        next = v.map((value, j) => value - share * step[j]);
        left = miss(next);
        share /= 2;
      } while (!(Math.hypot(...left) < size) && share > 0.1);
      if (!(Math.hypot(...left) < size) || Math.hypot(...next) > 12) return null;
      [v, e] = [next, left];
    }
    return Math.hypot(...e) < exact ? v : null;
  }

  /**
   * Starting velocity of the geodesic that reaches the other posture after 1 s, or
   * null. Its length is the distance between the two. Without a good `guess`, the other
   * posture is approached in steps, so that the answer is the direct way and not a detour.
   */
  function connect(from, to, guess = null, exact = 1e-9) {
    if (guess) {
      const found = search(from, to, guess, exact);
      if (found) return found;
    }
    const whole = difference(from, to);
    const pieces = Math.max(1, Math.ceil(Math.hypot(...whole) / 0.5));
    let v = whole.map((value) => value / pieces);
    for (let i = 1; i <= pieces; i++) {
      const part = whole.map((value) => value * i / pieces);
      const angle = Math.hypot(part[0], part[1], part[2]);
      const k = angle < 1e-12 ? 0.5 : Math.sin(angle / 2) / angle;
      const at = { q: multiply(from.q, [k * part[0], k * part[1], k * part[2], Math.cos(angle / 2)]), phi: from.phi + part[3] };
      v = search(from, at, i > 1 ? v.map((value) => value * i / (i - 1)) : v, i < pieces ? 1e-2 : exact);
      if (!v) return null;
    }
    return v;
  }

  // --- The hand ---

  const mix = (a, u, b, v) => u.map((value, i) => a * value + b * v[i]);
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

  /** Positions of the elbow and the hand, from the shoulder. */
  function joints({ q, phi }) {
    const [upper, bend] = axes(q);
    return { elbow: upper.map((v) => v * L1), hand: mix(L1 + L2 * Math.cos(phi), upper, L2 * Math.sin(phi), bend) };
  }

  /** Velocity of the hand, and the matrix that gives it from the arm's velocity, as three rows. */
  function jacobian({ q, phi }) {
    const [a, b, n] = axes(q);
    const [x, y] = [L1 + L2 * Math.cos(phi), L2 * Math.sin(phi)];
    return [0, 1, 2].map((i) => [y * n[i], -x * n[i], x * b[i] - y * a[i], L2 * Math.cos(phi) * b[i] - y * a[i]]);
  }
  const handVelocity = (posture, v) => jacobian(posture).map((row) => row.reduce((sum, k, i) => sum + k * v[i], 0));

  /**
   * The posture that puts the hand at a point, or null if that is out of reach. With
   * `swivel` 0 the elbow points straight down, and a positive one lifts it to the right.
   */
  function posture(hand, swivel) {
    const d = Math.hypot(...hand);
    if (d <= Math.abs(L1 - L2) || d >= L1 + L2) return null;
    const ahead = hand.map((v) => v / d);
    let down = [ahead[2] * ahead[0], ahead[2] * ahead[1], ahead[2] * ahead[2] - 1];
    const k = Math.hypot(...down);
    down = down.map((v) => v / k);
    const out = mix(Math.cos(swivel), down, -Math.sin(swivel), cross(ahead, down));
    const c = (d ** 2 + L1 ** 2 - L2 ** 2) / (2 * L1 * d);
    const s = Math.sqrt(1 - c * c);
    const [upper, bend] = [mix(c, ahead, s, out), mix(s, ahead, -c, out)];
    return { q: fromAxes([upper, bend, cross(upper, bend)]), phi: Math.PI - Math.acos((L1 ** 2 + L2 ** 2 - d ** 2) / (2 * L1 * L2)) };
  }

  /** The swivel angle of a posture. */
  function swivel(at) {
    const { elbow, hand } = joints(at);
    const d = Math.hypot(...hand);
    const ahead = hand.map((v) => v / d);
    const down = [ahead[2] * ahead[0], ahead[2] * ahead[1], ahead[2] * ahead[2] - 1];
    const side = cross(ahead, down);
    const on = (u) => elbow.reduce((sum, v, i) => sum + v * u[i], 0);
    return Math.atan2(-on(side), on(down));
  }

  return { L1, L2, axes, difference, metric, inner, length, freeAcceleration, free, connect, solve, joints, jacobian, handVelocity, posture, swivel };
})();

if (typeof module !== "undefined") module.exports = Arm3D;
