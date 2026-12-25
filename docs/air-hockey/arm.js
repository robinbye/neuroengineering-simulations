// The two-link arm of the 2015 paper, and how it hits the puck. No drawing here.
// The first part is the same model as src/python/geodesics/arm.py, and
// src/python/tests/test_air_hockey.py checks it. The arm moves in a horizontal
// plane. Joint angles are [shoulder, elbow] in rad, and the shoulder is the origin.
"use strict";

const Arm = (() => {
  const G = typeof module !== "undefined" ? require("./geometry.js") : Geometry;

  // Biess et al. (2011), as in the paper: lengths (m), masses (kg), distances to
  // the centres of mass (m) and moments of inertia (kg m^2).
  const [L1, L2, M1, M2, A1, A2, I1X, I2X] = [0.30, 0.345, 2.52, 2.07, 0.142, 0.225, 0.019, 0.021];
  const I1 = I1X + M1 * A1 ** 2 + M2 * L1 ** 2;
  const I3 = I2X + M2 * A2 ** 2;
  const I5 = M2 * L1 * A2;

  /** Mass-inertia matrix [J11, J12, J22], which measures kinetic energy. */
  function inertia([, elbow]) {
    const c = Math.cos(elbow);
    return [I1 + I3 + 2 * I5 * c, I3 + I5 * c, I3];
  }

  /** Acceleration of the joints in free motion, without muscle force. */
  function acceleration(angles, [v1, v2]) {
    const [j11, j12, j22] = inertia(angles);
    const k = I5 * Math.sin(angles[1]) / (j11 * j22 - j12 ** 2);
    return [
      k * (j12 * v1 ** 2 + 2 * j22 * v1 * v2 + j22 * v2 ** 2),
      -k * (j11 * v1 ** 2 + 2 * j12 * v1 * v2 + j12 * v2 ** 2),
    ];
  }

  /** Length of a joint velocity in the kinetic-energy metric. */
  function length(angles, [v1, v2]) {
    const [j11, j12, j22] = inertia(angles);
    return Math.sqrt(j11 * v1 ** 2 + 2 * j12 * v1 * v2 + j22 * v2 ** 2);
  }

  const elbowAt = ([a]) => [L1 * Math.cos(a), L1 * Math.sin(a)];

  function hand([a, b]) {
    return [L1 * Math.cos(a) + L2 * Math.cos(a + b), L1 * Math.sin(a) + L2 * Math.sin(a + b)];
  }

  function handVelocity([a, b], [va, vb]) {
    return [
      -L1 * Math.sin(a) * va - L2 * Math.sin(a + b) * (va + vb),
      L1 * Math.cos(a) * va + L2 * Math.cos(a + b) * (va + vb),
    ];
  }

  /** Joint angles that put the hand at a point, with the elbow to the right. */
  function jointAngles([x, y]) {
    const d = Math.hypot(x, y);
    if (d > L1 + L2 || d < Math.abs(L1 - L2)) throw new RangeError("out of reach");
    return [
      Math.atan2(y, x) - Math.acos((d ** 2 + L1 ** 2 - L2 ** 2) / (2 * L1 * d)),
      Math.PI - Math.acos((L1 ** 2 + L2 ** 2 - d ** 2) / (2 * L1 * L2)),
    ];
  }

  /** Free motion for `duration` (may be negative), in `steps` Runge-Kutta steps. */
  function geodesic(angles, velocity, duration, steps) {
    const h = duration / steps;
    const rate = ([a, b, va, vb]) => [va, vb, ...acceleration([a, b], [va, vb])];
    const ahead = (s, k, f) => s.map((v, i) => v + f * k[i]);
    let s = [...angles, ...velocity];
    const path = [s];
    for (let i = 0; i < steps; i++) {
      const k1 = rate(s);
      const k2 = rate(ahead(s, k1, h / 2));
      const k3 = rate(ahead(s, k2, h / 2));
      const k4 = rate(ahead(s, k3, h));
      s = s.map((v, j) => v + h / 6 * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]));
      path.push(s);
    }
    return path.map(([a, b, va, vb]) => ({ angles: [a, b], velocity: [va, vb] }));
  }

  /** Starting velocity of the geodesic that goes from one posture to another in 1 s. */
  function connect(from, to) {
    const miss = (v) => {
      const end = geodesic(from, v, 1, 40).at(-1).angles;
      return [end[0] - to[0], end[1] - to[1]];
    };
    let v = [to[0] - from[0], to[1] - from[1]];
    for (let i = 0; i < 30; i++) {
      const e = miss(v);
      if (Math.hypot(...e) < 1e-11) return v;
      const d = 1e-6;
      const p = miss([v[0] + d, v[1]]).map((x, j) => (x - e[j]) / d);
      const q = miss([v[0], v[1] + d]).map((x, j) => (x - e[j]) / d);
      const det = p[0] * q[1] - q[0] * p[1];
      v = [v[0] - (q[1] * e[0] - q[0] * e[1]) / det, v[1] - (p[0] * e[1] - p[1] * e[0]) / det];
    }
    throw new Error("no geodesic found");
  }

  /** 36 geodesics of equal length in the kinetic-energy metric, from one posture. */
  function fan(angles, reach, steps) {
    return Array.from({ length: 36 }, (_, i) => {
      const direction = [Math.cos(i * Math.PI / 18), Math.sin(i * Math.PI / 18)];
      const k = reach / length(angles, direction);
      return geodesic(angles, direction.map((v) => v * k), 1, steps).map((p) => p.angles);
    });
  }

  // --- The game. These choices are ours, except where a paper is named. ---

  const REST = [0, 0.33]; // hand at rest, from the shoulder; the starting point in the papers
  const SHOULDER = [0.21, 0, -0.18]; // from the egocentre, as in the 2021 paper
  const ARM_HEIGHT = 0.09; // of the arm's plane above the table
  const EYE_HEIGHT = ARM_HEIGHT - SHOULDER[2];
  const TO_TABLE = 0.2; // from the egocentre to the near end of the table
  const MOVE_TIME = 0.5; // s, from rest until the hit
  const RETURN_TIME = 0.7;
  const SERVE_SPEED = 2; // m/s
  const SHOT_SPEED = 3;
  const TICK = 0.001; // s between the saved positions of the puck
  const malletRadius = (size) => 0.048 * size.scale;

  // Where the puck starts at the far end (as a share of the half width), which side
  // it bounces off on the way, and where it is hit: metres to the right of the eyes.
  const SERVES = [
    { from: 0.1, bank: 0, hitAt: 0.36 },
    { from: 0.75, bank: 1, hitAt: 0.03 },
    { from: 0.6, bank: 0, hitAt: 0.4 },
    { from: 0.3, bank: 0, hitAt: 0.02 },
  ];

  const tableCentre = (size) => [0, TO_TABLE + size.halfLength, -EYE_HEIGHT];
  const shoulder = (size) => [SHOULDER[0], -size.halfLength - TO_TABLE]; // from the table's middle

  /**
   * How far along its path the hand is, from 0 at rest to 1 at the hit, and its
   * rate. Along a geodesic, this cubic curve is the movement with the least
   * squared acceleration, measured in the kinetic-energy metric.
   */
  function timing(t, start, speed) {
    const cubic = (x, a, b, ma, mb) => [
      a * (1 - 3 * x ** 2 + 2 * x ** 3) + b * (3 * x ** 2 - 2 * x ** 3) + ma * (x - 2 * x ** 2 + x ** 3) + mb * (x ** 3 - x ** 2),
      (b - a) * (6 * x - 6 * x ** 2) + ma * (1 - 4 * x + 3 * x ** 2) + mb * (3 * x ** 2 - 2 * x),
    ];
    const out = (t - start) / MOVE_TIME;
    if (out <= 0) return { along: 0, rate: 0 };
    if (out <= 1) {
      const [along, slope] = cubic(out, 0, 1, 0, speed * MOVE_TIME);
      return { along, rate: slope / MOVE_TIME };
    }
    const back = (out - 1) * MOVE_TIME / RETURN_TIME;
    if (back >= 1) return { along: 0, rate: 0 };
    const [along, slope] = cubic(back, 1, 0, speed * RETURN_TIME, 0);
    return { along, rate: slope / RETURN_TIME };
  }

  /**
   * One serve and the attempt to hit it. The player starts to move MOVE_TIME
   * before the expected hit. With `expects` "real", the player knows how the puck
   * really moves. With "looks", the player expects it to go on as it looks at that
   * moment: along the same line of sight, but steadily in perceived space.
   */
  function round({ from, bank, hitAt }, size, expects) {
    const hx = size.halfWidth - size.puckRadius;
    const hy = size.halfLength - size.puckRadius;
    const goal = 0.15 * size.scale;
    const reach = size.puckRadius + malletRadius(size);
    const origin = shoulder(size);
    const eye = tableCentre(size);

    // The real course of the puck up to the hit
    const start = [from * hx, hy];
    const target = [hitAt, origin[1] + 0.48 + reach];
    const unfolded = bank ? 2 * bank * hx - target[0] : target[0];
    const distance = Math.hypot(unfolded - start[0], target[1] - start[1]);
    const served = [(unfolded - start[0]) / distance, (target[1] - start[1]) / distance].map((v) => v * SERVE_SPEED);
    const hitTime = distance / SERVE_SPEED;
    const incoming = bank ? [-served[0], served[1]] : served;

    // The shot: straight at the middle of the goal. A smooth, heavy mallet pushes
    // only along the line between the centres, which gives its place and speed.
    const aim = [-target[0], size.halfLength - target[1]];
    const shot = aim.map((v) => v * SHOT_SPEED / Math.hypot(...aim));
    const change = [shot[0] - incoming[0], shot[1] - incoming[1]];
    const push = Math.hypot(...change);
    const normal = change.map((v) => v / push);
    const needed = (SHOT_SPEED ** 2 - SERVE_SPEED ** 2) / (2 * push);
    const contact = target.map((v, i) => v - reach * normal[i] - origin[i]);

    // The hand's path is the geodesic from rest to the hit, with a little to spare.
    const rest = jointAngles(REST);
    const end = jointAngles(contact);
    const velocity = connect(rest, end);
    const last = geodesic(rest, velocity, 1, 40).at(-1);
    const forward = handVelocity(last.angles, last.velocity);
    const speed = needed / (forward[0] * normal[0] + forward[1] * normal[1]);
    const [before, after] = [geodesic(rest, velocity, -0.5, 50), geodesic(rest, velocity, 2, 200)];
    function posture(along) {
      const path = along < 0 ? before : after;
      const x = Math.min(path.length - 1.001, Math.abs(along) * 100);
      const [p, q] = [path[Math.floor(x)].angles, path[Math.floor(x) + 1].angles];
      return p.map((v, i) => v + (x % 1) * (q[i] - v));
    }

    // When does the player expect the puck?
    const decided = hitTime - MOVE_TIME;
    let expected = hitTime;
    if (expects === "looks") {
      const seen = (p) => [eye[0] + p[0], eye[1] + p[1], eye[2]];
      const [now, then] = [target.map((v, i) => v - incoming[i] * MOVE_TIME), target].map(seen);
      const r = G.norm(now);
      const radial = G.dot(now, [...incoming, 0]) / r;
      const turning = Math.sqrt(SERVE_SPEED ** 2 - radial ** 2) / r;
      const angle = Math.acos(G.dot(now, then) / r / G.norm(then));
      expected = decided + angle / turning;
    }
    const startMoving = expected - MOVE_TIME;
    const anglesAt = (t) => posture(timing(t, startMoving, speed).along);
    const handAt = (t) => hand(anglesAt(t)).map((v, i) => v + origin[i]);

    // Let the puck go, and see what happens.
    const puck = { position: start, velocity: served };
    const course = [];
    const limit = Math.max(expected + RETURN_TIME, hitTime + Math.hypot(...aim) / SHOT_SPEED) + 0.5;
    let [result, stopped, struck] = ["none", null, null];
    for (let t = 0; t < limit; t += TICK) {
      course.push({ position: [...puck.position], velocity: [...puck.velocity] });
      if (stopped !== null) {
        if (t > Math.max(stopped, expected + RETURN_TIME) + 0.4) break;
        continue;
      }
      const next = puck.position.map((v, i) => v + puck.velocity[i] * TICK);
      if (Math.abs(next[0]) > hx) {
        next[0] = Math.sign(next[0]) * 2 * hx - next[0];
        puck.velocity = [-puck.velocity[0], puck.velocity[1]];
      }
      if (Math.abs(next[1]) > hy) {
        if (Math.abs(next[0]) < goal - size.puckRadius / 2) {
          result = next[1] > 0 ? "goal" : "conceded";
          stopped = t;
          puck.velocity = [0, 0];
        } else {
          next[1] = Math.sign(next[1]) * 2 * hy - next[1];
          puck.velocity = [puck.velocity[0], -puck.velocity[1]];
        }
      }
      const [m0, m1] = [handAt(t), handAt(t + TICK)];
      const gap = next.map((v, i) => v - m1[i]);
      const close = Math.hypot(...gap);
      const moving = m1.map((v, i) => (v - m0[i]) / TICK);
      const n = gap.map((v) => v / close);
      const approach = n[0] * (puck.velocity[0] - moving[0]) + n[1] * (puck.velocity[1] - moving[1]);
      if (close < reach && approach < 0 && stopped === null) {
        struck ??= t;
        puck.velocity = puck.velocity.map((v, i) => v - 2 * approach * n[i]);
        for (const i of [0, 1]) next[i] += n[i] * 2 * (reach - close);
      }
      puck.position = next;
    }
    return {
      duration: course.length * TICK, hitTime, expected, startMoving, result, struck, goalTime: stopped, target, anglesAt, handAt,
      rest, end, contact: contact.map((v, i) => v + origin[i]), decided,
      plan: after.slice(0, 101).map((p) => p.angles),
      at(t) {
        const { position, velocity: v } = course[Math.min(course.length - 1, Math.max(0, Math.floor(t / TICK + 1e-6)))];
        return { position, velocity: v };
      },
    };
  }

  /** All serves, one after the other. */
  function game(size, expects) {
    const rounds = SERVES.map((serve) => round(serve, size, expects));
    let from = 0;
    for (const r of rounds) {
      r.from = from;
      from += r.duration;
    }
    return { rounds, duration: from, roundAt: (t) => rounds.findLast((r) => r.from <= t) ?? rounds[0] };
  }

  return {
    L1, L2, REST, SHOULDER, ARM_HEIGHT, EYE_HEIGHT, inertia, acceleration, length, elbowAt, hand, handVelocity,
    jointAngles, geodesic, connect, fan, shoulder, tableCentre, malletRadius, game,
  };
})();

if (typeof module !== "undefined") module.exports = Arm;
