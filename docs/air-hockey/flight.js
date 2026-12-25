// A ball in the air, and how its acceleration looks. No drawing here. The second
// part uses the same mathematics as src/python/geodesics/visual.py, and
// src/python/tests/test_air_hockey.py checks it. The egocentre is the origin, x is
// to the right, y straight ahead and z up. Units are metres and seconds.
"use strict";

const Flight = (() => {
  const G = typeof module !== "undefined" ? require("./geometry.js") : Geometry;

  // --- The throw. These values are our own choice, not from the papers. ---

  const GRAVITY = 9.81;
  const EYE_HEIGHT = 1.6; // above the floor
  const NEAR = 6; // from the machine to the eyes
  const mouth = (distance = NEAR) => [0, distance, 0]; // where the ball leaves the machine: at eye level
  const HAND = [0.2, 0.55, -0.25]; // within reach of the right hand
  const REST = 0.5; // s that the ball stays at the end, before the next throw
  const THROWS = {
    lob: { to: HAND, time: 1.1 },
    fast: { to: HAND, time: 0.5 },
    // The next four are for the player who catches.
    high: { to: [0.35, 0.4, 0.2], time: 1.1 },
    chest: { to: [-0.1, 0.5, -0.2], time: 0.5 },
    wide: { to: [0.62, 0.4, 0.02], time: 0.9 },
    low: { to: [-0.08, 0.45, -0.52], time: 0.8 },
    past: { to: [1.2, -0.6, 0.1], time: 0.9 }, // out of reach, to the right of the head
    // These leave at 45 degrees. The first would hit the eyes, and stops half a metre from
    // them. The others are back at eye level after 30 % less or more than the distance:
    // one lands in front of the observer, and the other one flies on behind.
    eyes: { range: 1, until: ({ position }) => G.norm(position) <= 0.5 || position[1] < 0 },
    short: { range: 0.7, until: ({ position }) => position[2] <= 0.05 - EYE_HEIGHT },
    long: { range: 1.3, until: ({ position }) => position[1] <= 0.5 },
  };

  /**
   * Where a throw is going and when it gets there. From further away, the ball leaves at
   * about the same angle but faster, so its path is an enlarged copy of the one from 6 m.
   */
  function course(name, distance = NEAR) {
    const { to, time, range } = THROWS[name];
    if (range) return { to: [0, distance * (1 - range), 0], time: Math.sqrt(2 * range * distance / GRAVITY) };
    return { to, time: time * Math.sqrt(distance / NEAR) };
  }

  /** Without air resistance, the starting velocity that takes the ball to its goal in time. */
  function launch(name, distance) {
    const { to, time } = course(name, distance);
    const velocity = to.map((v, i) => (v - mouth(distance)[i]) / time);
    velocity[2] += GRAVITY * time / 2;
    return velocity;
  }

  /** The ball in free flight at time t, whatever is in the way. */
  function fly(name, t, distance) {
    const start = launch(name, distance);
    const position = start.map((v, i) => mouth(distance)[i] + v * t);
    position[2] -= GRAVITY * t ** 2 / 2;
    return { position, velocity: [start[0], start[1], start[2] - GRAVITY * t] };
  }

  const lasting = {}; // worked out once for each throw
  function duration(name, distance = NEAR) {
    const { time } = course(name, distance);
    const { until } = THROWS[name];
    if (!until) return time;
    const key = `${name} ${distance}`;
    if (lasting[key]) return lasting[key];
    let [early, late] = [time / 2, 2 * time];
    for (let i = 0; i < 50; i++) {
      const middle = (early + late) / 2;
      if (until(fly(name, middle, distance))) late = middle;
      else early = middle;
    }
    lasting[key] = early;
    return early;
  }
  const period = (name, distance) => duration(name, distance) + REST;

  /** The ball at time t. After its flight, it stays where it is. */
  function ball(name, t, distance) {
    const end = duration(name, distance);
    if (t <= end) return fly(name, t, distance);
    return { position: fly(name, end, distance).position, velocity: [0, 0, 0] };
  }

  // --- How it looks ---

  /**
   * The acceleration that something seems to have when it really has the
   * acceleration `real`. This is the covariant acceleration in perceived space:
   * the real one plus the seeming one of steady motion. The latter is v^2/r long.
   *
   * For a ball that is at eye level and will hit the eyes, gravity cancels out: what
   * is left points along the line of sight. If it also flies at 45 degrees, nothing is
   * left at all. The distance does not matter: only the share of it that the ball
   * covers before it is back at eye level. If that is 1 + s, a ball at 45 degrees seems to
   * accelerate upwards at first, with s times gravity, or downwards if s is negative.
   */
  const seemingAcceleration = (point, velocity, real) => G.add(real, G.illusoryAcceleration(point, velocity));

  /** The distance within which motion at this speed seems to add more than gravity. */
  const evenDistance = (velocity) => G.dot(velocity, velocity) / GRAVITY;

  return { GRAVITY, EYE_HEIGHT, NEAR, mouth, THROWS, launch, duration, period, ball, fly, seemingAcceleration, evenDistance };
})();

if (typeof module !== "undefined") module.exports = Flight;
