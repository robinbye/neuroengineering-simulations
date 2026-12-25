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
  const MOUTH = [0, 6, 0]; // where the ball leaves the machine: at eye level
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
    // Leaves at 45 degrees and would hit the eyes. It stops at half a metre from them.
    eyes: { to: [0, 0, 0], time: Math.sqrt(2 * MOUTH[1] / GRAVITY), stop: 0.5 },
  };

  /** Without air resistance, the starting velocity that takes the ball to its goal in time. */
  function launch(name) {
    const { to, time } = THROWS[name];
    const velocity = to.map((v, i) => (v - MOUTH[i]) / time);
    velocity[2] += GRAVITY * time / 2;
    return velocity;
  }

  /** The ball in free flight at time t, whatever is in the way. */
  function fly(name, t) {
    const start = launch(name);
    const position = start.map((v, i) => MOUTH[i] + v * t);
    position[2] -= GRAVITY * t ** 2 / 2;
    return { position, velocity: [start[0], start[1], start[2] - GRAVITY * t] };
  }

  for (const [name, course] of Object.entries(THROWS)) {
    course.lasts = course.time;
    if (!course.stop) continue;
    let [early, late] = [course.time / 2, course.time];
    for (let i = 0; i < 50; i++) {
      const middle = (early + late) / 2;
      if (G.norm(fly(name, middle).position) > course.stop) early = middle;
      else late = middle;
    }
    course.lasts = early;
  }

  const duration = (name) => THROWS[name].lasts;
  const period = (name) => duration(name) + REST;

  /** The ball at time t. After its flight, it stays where it is. */
  function ball(name, t) {
    if (t <= duration(name)) return fly(name, t);
    return { position: fly(name, duration(name)).position, velocity: [0, 0, 0] };
  }

  // --- How it looks ---

  /**
   * The acceleration that something seems to have when it really has the
   * acceleration `real`. This is the covariant acceleration in perceived space:
   * the real one plus the seeming one of steady motion. The latter is v^2/r long.
   *
   * For a ball that is at eye level and will hit the eyes, gravity cancels out: what
   * is left points along the line of sight. If it also flies at 45 degrees, nothing is
   * left at all.
   */
  const seemingAcceleration = (point, velocity, real) => G.add(real, G.illusoryAcceleration(point, velocity));

  /** The distance within which motion at this speed seems to add more than gravity. */
  const evenDistance = (velocity) => G.dot(velocity, velocity) / GRAVITY;

  return { GRAVITY, EYE_HEIGHT, MOUTH, THROWS, launch, duration, period, ball, fly, seemingAcceleration, evenDistance };
})();

if (typeof module !== "undefined") module.exports = Flight;
