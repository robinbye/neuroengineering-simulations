// The player who catches the ball. No drawing here. The arm is the one in arm3d.js,
// and src/python/tests/test_air_hockey.py checks the parts that have an answer to
// compare with. Positions are from the egocentre, in metres, as in flight.js.
//
// What comes from the papers: the hand moves along geodesics in the kinetic-energy
// metric, with the least metric acceleration, in submovements that are planned
// every 100 ms while the previous one is carried out. The muscles that hold the arm
// against gravity are left out, since they do not change the geodesics. The choice of
// where to catch the ball and with which posture is ours, but follows the same rule:
// the one that takes the least effort.
"use strict";

const Catch = (() => {
  const node = typeof module !== "undefined";
  const G = node ? require("./geometry.js") : Geometry;
  const S = node ? require("./arm3d.js") : Arm3D;
  const F = node ? require("./flight.js") : Flight;
  const { SHOULDER } = node ? require("./arm.js") : Arm;

  const INTERVAL = 0.1; // s, for planning a submovement and for carrying it out
  const SOONEST = 0.1; // s, the shortest movement that is planned
  const FASTEST = 4; // m/s from start to goal, which means a top speed of about 6
  const LONGEST = 1.5; // s, how far ahead the player looks
  const PALM = 0.03; // from the middle of the hand to the surface of the ball
  const GIVE = 0.25; // s in which the arm comes to rest with the ball, less if it would move more than 8 cm
  const HOLD = 0.6;
  const RETURN = 0.7;
  const SLIP = 0.05; // m, how far off the middle of the palm the ball may be
  const REST = S.posture([0.02, 0.27, -0.32], 0.2);
  const mass = (radius) => (radius < 0.06 ? 0.058 : 0.43); // tennis ball or football, in kg
  const BOUNCE_TICK = 0.004;

  // --- What the player expects ---

  /** Where the player expects a ball to be `ahead` seconds from now, and how it moves. */
  function expected(kind, { position, velocity }, ahead) {
    if (kind === "looks") {
      const [before, at] = G.geodesic(position, velocity, [ahead - 1e-4, ahead]);
      return { position: at, velocity: G.scale(G.add(at, G.scale(before, -1)), 1e4) };
    }
    const fall = kind === "real" ? F.GRAVITY : 0;
    const at = G.add(position, G.scale(velocity, ahead));
    at[2] -= fall * ahead ** 2 / 2;
    return { position: at, velocity: [velocity[0], velocity[1], velocity[2] - fall * ahead] };
  }

  /** Normally distributed numbers that are the same each time. */
  function randomiser(seed) {
    let s = (seed * 7919 + 1) % 2147483647;
    const next = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 5; i++) next();
    return () => Math.sqrt(-2 * Math.log(next())) * Math.cos(2 * Math.PI * next());
  }

  /**
   * What the player believes at each look. `error` is the error across the line of sight
   * and `depth` the error along it, both as shares of the distance. If they are equal, the
   * error has the same size everywhere in perceived space. The player judges where the ball
   * is and how it moves from all looks so far: the best straight line through the errors,
   * where a look counts more if it is closer, and its direction more than its distance.
   */
  function sight(ballAt, error, depth, seed) {
    if (!error) return (now) => ballAt(now * INTERVAL);
    const random = randomiser(seed);
    const slips = [];
    return (now) => {
      while (slips.length <= now) {
        const time = slips.length * INTERVAL;
        const { position } = ballAt(time);
        const r = G.norm(position);
        const ahead = G.scale(position, 1 / r);
        const slip = [random(), random(), random()].map((v) => v * error * r);
        const off = G.add(slip, G.scale(ahead, (depth / error - 1) * G.dot(slip, ahead)));
        const weight = ahead.map((u, i) => ahead.map((w, j) => ((i === j) + ((error / depth) ** 2 - 1) * u * w) / r ** 2));
        slips.push({ time, weight, off });
      }
      // Least squares: three equations for the offset now and three for its rate of change
      const sums = Array.from({ length: 6 }, () => Array(7).fill(0));
      for (const { time, weight, off } of slips.slice(0, now + 1)) {
        const ago = time - now * INTERVAL;
        for (let i = 0; i < 3; i++) {
          for (let j = 0; j < 3; j++) {
            const w = weight[i][j];
            sums[i][j] += w;
            sums[i][j + 3] += w * ago;
            sums[i + 3][j] += w * ago;
            sums[i + 3][j + 3] += w * ago ** 2;
            sums[i][6] += w * off[j];
            sums[i + 3][6] += w * ago * off[j];
          }
        }
      }
      const found = S.solve(sums);
      const { position, velocity } = ballAt(now * INTERVAL);
      return { position: G.add(position, found.slice(0, 3)), velocity: G.add(velocity, found.slice(3)) };
    };
  }

  /** Where the hand must be to catch a ball: behind it, on its way. From the shoulder. */
  function handFor({ position, velocity }, radius) {
    const k = (radius + PALM) / G.norm(velocity);
    return position.map((v, i) => v + k * velocity[i] - SHOULDER[i]);
  }

  // --- Planning ---

  /** Postures that a right arm can take without going through the body or bending too far. */
  function possible(posture, hand) {
    if (!posture || hand[1] < 0.2 || posture.phi < 0.12 || posture.phi > 2.45) return false;
    const { elbow } = S.joints(posture);
    // The elbow stays out of the chest and not far above the shoulder.
    return elbow[2] < 0.12 && (elbow[1] > 0.1 || elbow[0] > -0.03) && elbow[1] > -0.2;
  }

  /**
   * The effort of the movement that ends at rest after `time`: metric acceleration
   * squared, added up over the movement. `x` is the way back from the goal to the
   * start and `v` its rate, in geodesic coordinates around the goal.
   */
  function effort(phi, x, v, time) {
    return 12 * S.inner(phi, x, x) / time ** 3 + 12 * S.inner(phi, x, v) / time ** 2 + 4 * S.inner(phi, v, v) / time;
  }

  /** The start of a movement, seen from its goal, in geodesic coordinates. */
  function fromGoal(goal, state, guess) {
    const x = S.connect(goal, state, guess, 1e-7);
    if (!x) return null;
    if (!state.velocity.some((v) => v)) return { x, v: [0, 0, 0, 0] };
    const h = 1e-3;
    const later = S.connect(goal, S.free(state, state.velocity.map((v) => v * h), 1), x, 1e-9);
    const earlier = S.connect(goal, S.free(state, state.velocity.map((v) => -v * h), 1), x, 1e-9);
    if (!later || !earlier) return null;
    return { x, v: later.map((value, i) => (value - earlier[i]) / (2 * h)) };
  }

  /** One way to catch the ball: at a moment and with a swivel angle. */
  function option(state, ball, swivel, time, radius, guess) {
    const hand = handFor(ball, radius);
    const goal = S.posture(hand, swivel);
    if (!possible(goal, hand)) return null;
    if (G.norm(G.add(hand, G.scale(S.joints(state).hand, -1))) > FASTEST * time) return null;
    const start = fromGoal(goal, state, guess);
    return start && { goal, ...start, time, swivel, ball, effort: effort(goal.phi, start.x, start.v, time) };
  }

  /** The easiest way to catch the ball where the player expects it, or null. */
  function plan(state, seen, expects, radius, delay) {
    let best = null;
    let near = null; // the answer for a similar movement, which saves time
    const attempt = (time, swivel, guess) => {
      if (time < SOONEST || time > LONGEST) return;
      const found = option(state, expected(expects, seen, time + delay), swivel, time, radius, guess);
      near = found && found.x;
      if (found && (!best || found.effort < best.effort)) best = found;
    };
    let step = 0; // the ball moves 6 cm from one moment to the next
    for (let time = SOONEST; time <= LONGEST; time += step) {
      const ball = expected(expects, seen, time + delay);
      const hand = handFor(ball, radius);
      step = Math.min(0.04, Math.max(0.005, 0.06 / G.norm(ball.velocity)));
      if (G.norm(hand) > S.L1 + S.L2 || hand[1] < 0.2) continue;
      for (let swivel = -0.6; swivel < 1.9; swivel += 0.3) attempt(time, swivel, near);
    }
    if (!best) return null;
    for (let [dt, ds] = [0.006, 0.15]; ds > 0.002; dt /= 2, ds /= 2) {
      const { time, swivel, x } = best;
      for (const [i, j] of [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, 1], [-1, 1], [1, -1]]) {
        attempt(time + i * dt, swivel + j * ds, x);
      }
    }
    return best;
  }

  // --- Moving ---

  /** The arm on the way to a goal, `t` seconds after the start. */
  function along({ goal, x, v, time }, t) {
    const s = Math.min(1, Math.max(0, t / time));
    const [a, da] = [1 - 3 * s ** 2 + 2 * s ** 3, (6 * s ** 2 - 6 * s) / time];
    const [b, db] = [time * (s - 2 * s ** 2 + s ** 3), 1 - 4 * s + 3 * s ** 2];
    const place = (p, q) => S.free(goal, x.map((value, i) => p * value + q * v[i]));
    const at = place(a, b);
    const h = 1e-4;
    const [p, q] = [place(a + h * da, b + h * db), place(a - h * da, b - h * db)];
    return { q: at.q, phi: at.phi, velocity: S.difference(q, p).map((value) => value / (2 * h)) };
  }

  /** The arm's velocity after a ball has stuck to the hand: the push goes through the hand only. */
  function impact(state, ballVelocity, mass) {
    const rows = S.jacobian(state);
    const [a, b, c, d, e, f] = S.metric(state.phi);
    const m = [[a, b, 0, 0], [b, c, 0, 0], [0, 0, d, e], [0, 0, e, f]];
    const total = m.map((row, i) => row.map((value, j) => value + mass * rows.reduce((sum, r) => sum + r[i] * r[j], 0)));
    const momentum = m.map((row, i) => row.reduce((sum, value, j) => sum + value * state.velocity[j], 0)
      + mass * rows.reduce((sum, r, k) => sum + r[i] * ballVelocity[k], 0));
    return S.solve(total.map((row, i) => [...row, momentum[i]]));
  }

  /** The hand, and three directions that move with it: along the forearm, the elbow's axis, and across both. */
  function handAxes(at) {
    const [upper, bend, axis] = S.axes(at.q);
    const [c, s] = [Math.cos(at.phi), Math.sin(at.phi)];
    return {
      hand: S.joints(at).hand,
      axes: [upper.map((v, i) => c * v + s * bend[i]), axis, bend.map((v, i) => c * v - s * upper[i])],
    };
  }

  /** What a ball does that was not caught: it bounces off the head, the floor and the wall behind. */
  function bounces({ position, velocity }, radius, time) {
    let [p, v] = [[...position], [...velocity]];
    const [middle, size] = [[0, -0.085, 0], 0.1 + radius];
    const course = [];
    for (let t = 0; t < time; t += BOUNCE_TICK) {
      const out = p.map((value, i) => value - middle[i]);
      const n = G.scale(out, 1 / G.norm(out));
      const inward = G.dot(v, n);
      if (G.norm(out) < size + 0.01 && inward < 0) v = v.map((value, i) => 0.6 * (value - 1.6 * inward * n[i]));
      if (p[2] <= radius - F.EYE_HEIGHT && v[2] < 0) v = [0.8 * v[0], 0.8 * v[1], -0.7 * v[2]];
      if (p[1] < -1.8 && v[1] < 0) v = [0.8 * v[0], -0.6 * v[1], 0.8 * v[2]];
      v = [v[0], v[1], v[2] - F.GRAVITY * BOUNCE_TICK];
      p = p.map((value, i) => value + v[i] * BOUNCE_TICK);
      p[2] = Math.max(p[2], radius - F.EYE_HEIGHT);
      course.push({ position: p, velocity: v });
    }
    return course;
  }

  /**
   * One throw and the attempt to catch the ball. `expects` is "real" (the player knows
   * how the ball flies), "straight" (the same without gravity) or "looks" (straight
   * and steady in perceived space). With `corrects`, there is a new plan every 100 ms.
   * `error`, `depth` and `seed` are explained at sight().
   */
  function attempt(name, { expects = "real", corrects = true, radius = 0.0335, error = 0, depth = error, seed = 1 } = {}) {
    const ballAt = (t) => F.fly(name, t);
    const look = sight(ballAt, error, depth, seed);
    const plans = []; // each with the moment when it begins, and when the player looked
    const still = { ...REST, velocity: [0, 0, 0, 0] };
    const armBefore = (t, list = plans) => {
      const current = list.findLast((p) => p.from <= t);
      return current ? along(current, t - current.from) : still;
    };
    // The ball's course ends in the hand, on the head, on the floor or behind the player.
    const passed = (t) => {
      const { position } = ballAt(t);
      return position[2] < radius - F.EYE_HEIGHT || position[1] < -0.8 || G.norm(G.add(position, [0, 0.085, 0])) < 0.1 + radius;
    };
    const TICK = 0.002;
    let [caught, end, closest] = [null, null, { gap: Infinity, time: 0 }];
    for (let i = 1; end === null; i++) {
      const t = i * TICK;
      // Looking and planning takes one interval. Then the movement begins.
      const turn = t / INTERVAL;
      if (Math.abs(turn - Math.round(turn)) < 1e-6 && (corrects || !plans.length)) {
        const from = t + INTERVAL;
        const seen = look(Math.round(turn));
        const next = plan(armBefore(from), seen, expects, radius, INTERVAL);
        if (next) plans.push({ ...next, from, looked: t, seen });
      }
      const ball = ballAt(t);
      const { hand } = S.joints(armBefore(t));
      const off = handFor(ball, radius).map((v, j) => v - hand[j]);
      const gap = G.norm(off);
      if (gap < closest.gap) closest = { gap, time: t };
      const forward = G.dot(off, ball.velocity) / G.norm(ball.velocity); // past the palm if positive
      const aside = Math.sqrt(Math.max(0, gap ** 2 - forward ** 2));
      if (forward >= 0 && forward < 0.06 && aside < SLIP) [caught, end] = [t, t];
      else if (passed(t)) end = t;
    }

    // Afterwards the arm gives way, holds the ball and goes back.
    const last = armBefore(end);
    const push = caught === null ? last.velocity : impact(last, ballAt(end).velocity, mass(radius));
    const give = Math.min(GIVE, 2 * 0.08 / (G.norm(S.handVelocity(last, push)) + 1e-9));
    const giving = (s) => S.free(last, push.map((v) => v * give * (s - s * s / 2)));
    const back = S.connect(giving(1), REST);
    const settled = end + GIVE + HOLD;
    const duration = settled + RETURN;
    function arm(t) {
      if (t <= end) return armBefore(t);
      if (t < settled) return giving(Math.min(1, (t - end) / give));
      const s = Math.min(1, (t - settled) / RETURN);
      return S.free(giving(1), back.map((v) => v * (3 * s * s - 2 * s ** 3)));
    }

    /** Which way the palm faces: ahead and up at rest, and then against the expected ball. */
    function palm(t) {
      let facing = [0, 0.8, 0.6];
      plans.forEach((p, i) => {
        if (p.from > t) return;
        const until = Math.min(t, end, plans[i + 1]?.from ?? Infinity);
        const s = Math.min(1, Math.max(0, until - p.from) / Math.min(p.time, 0.3));
        const goal = G.scale(p.ball.velocity, -1 / G.norm(p.ball.velocity));
        const mixed = facing.map((v, j) => v + (3 * s * s - 2 * s ** 3) * (goal[j] - v));
        facing = G.scale(mixed, 1 / (G.norm(mixed) || 1));
      });
      return facing;
    }

    // A caught ball stays where it is in the hand. A missed one bounces on.
    const hands = (t) => handAxes(arm(t));
    const inHand = caught === null ? null : (() => {
      const { hand, axes } = hands(end);
      const off = ballAt(end).position.map((v, i) => v - SHOULDER[i] - hand[i]);
      return axes.map((u) => G.dot(u, off));
    })();
    const rolling = caught === null ? bounces(ballAt(end), radius, duration - end) : null;
    function ball(t) {
      if (t <= end) return ballAt(t);
      if (!inHand) return rolling[Math.min(rolling.length - 1, Math.floor((t - end) / BOUNCE_TICK))];
      const { hand, axes } = hands(t);
      return { position: hand.map((v, i) => v + SHOULDER[i] + axes.reduce((sum, u, j) => sum + u[i] * inHand[j], 0)), velocity: [0, 0, 0] };
    }
    /** Where the player expects the ball to be at a later moment, according to the plan of `t`. */
    const planAt = (t) => (t <= end && plans.findLast((p) => p.from <= t)) || null;
    const belief = (p, t) => expected(expects, p.seen, t - p.looked).position;
    return { name, radius, plans, caught, end, closest, duration, arm, palm, ball, planAt, belief };
  }

  /**
   * How much effort each way of catching the ball takes, for a player at rest who
   * knows how it flies and begins to move after `from` seconds: rows of swivel angles.
   */
  function landscape(name, radius, from, columns = 28, rows = 24) {
    const state = { ...REST, velocity: [0, 0, 0, 0] };
    const reachable = [];
    for (let t = from + SOONEST; t < F.duration(name) + 0.6; t += 0.002) {
      const hand = handFor(F.fly(name, t), radius);
      if (hand[1] >= 0.2 && G.norm(hand) < S.L1 + S.L2 && hand[2] > -0.6) reachable.push(t);
    }
    if (!reachable.length) return null;
    const [first, last] = [reachable[0], reachable.at(-1)];
    const [lowest, highest] = [-0.6, 1.8];
    const cells = [];
    let guess = null;
    for (let i = 0; i < columns; i++) {
      const t = first + (last - first) * (i + 0.5) / columns;
      const column = [];
      for (let j = 0; j < rows; j++) {
        const swivel = lowest + (highest - lowest) * (j + 0.5) / rows;
        const found = option(state, F.fly(name, t), swivel, t - from, radius, guess);
        if (found) guess = found.x;
        column.push(found ? found.effort : null);
      }
      guess = null;
      cells.push(column);
    }
    return { first, last, lowest, highest, cells };
  }

  return { REST, SHOULDER, INTERVAL, PALM, expected, handFor, possible, option, plan, along, effort, fromGoal, impact, randomiser, sight, attempt, landscape };
})();

if (typeof module !== "undefined") module.exports = Catch;
