// Runs the page: time, controls, and which drawings need to be made again.
"use strict";

{
  const $ = (id) => document.getElementById(id);
  const G = Geometry;

  const DOT_STEP = 0.5; // s between dots on the curves, as in the paper
  const STEPS = 48; // straight pieces in each curve
  const MARK_STEP = 0.1; // s between the marks in perceived space
  // How long the curves are followed, in s for each metre of distance.
  const SPHERE_TIME = Math.PI; // until they meet again on the far side
  const TILTED_TIME = 1.7; // 8.5 s from 5 m, as in the paper

  const state = {
    setup: "watch", held: null, path: "bank", ball: { throw: "lob", radius: 0.0335, distance: Flight.NEAR }, time: 0, playing: !matchMedia("(prefers-reduced-motion: reduce)").matches,
    rate: 1 / 3, eyeHeight: 0.8, size: G.table(2), zoom: 1, seed: 1, attempt: false,
    figureView: [-55, 22], roomView: [-32, 24], perceivedView: [-60, 28],
  };
  const canvases = {};
  for (const id of ["room", "eye", "sphere", "tilted", "perceived", "chart", "above", "joints", "ways", "pace"]) {
    canvases[id] = { element: $(id), view: $(id).getContext("2d"), visible: true };
  }
  const rad = (degrees) => degrees * Math.PI / 180;

  let room = null; // the figures are shown while it loads
  Room.create().then((made) => {
    room = made;
    arrangeRoom();
    refresh();
  }).catch((error) => {
    console.error(error);
    for (const id of ["room", "eye"]) {
      const message = document.createElement("p");
      message.className = "failed";
      message.textContent = "This browser cannot show 3D graphics (WebGL is off or missing). The figures below still work.";
      $(id).replaceWith(message);
      delete canvases[id];
    }
    refresh();
  });

  // --- What to draw ---

  /** Points on 36 geodesics, and dots at equal steps in time. */
  function fanCurves(plane, point, duration) {
    const step = dotStep();
    const times = Array.from({ length: STEPS + 1 }, (_, i) => duration * i / STEPS);
    const marks = Array.from({ length: Math.floor(duration / step) + 1 }, (_, i) => i * step);
    const velocities = G.fan(plane, point);
    return {
      curves: velocities.map((v) => G.geodesic(point, v, times)),
      dots: velocities.map((v) => G.geodesic(point, v, marks)),
    };
  }

  /** The box of Figure 6 or 7, in m, large enough for the whole table. */
  function boxOf(id) {
    const half = throwing() ? Math.ceil(7 * enlarged()) : Math.ceil(4 * state.size.halfLength + 0.8) / 2;
    const shift = id === "tilted" ? 0.4 * half : 0;
    return [[-half, half], [shift - half, shift + half], [-shift - half, half - shift]];
  }

  // --- How the puck and the ball move ---

  let game = null; // the serves, in the setup with the arm
  let catching = null; // the throw and the attempt to catch it, in the setup with the player
  const throwing = () => state.setup === "ball" || state.setup === "catch"; // a ball in the air
  const ballAt = (t) => (catching ? catching.ball(t) : Flight.ball(state.ball.throw, t, state.ball.distance));
  const enlarged = () => (state.setup === "ball" ? state.ball.distance / Flight.NEAR : 1); // for long throws
  const dotStep = () => DOT_STEP * enlarged();
  // The floor between the observer and the machine, in the form of a table
  const FLOOR = { scale: 2, halfWidth: 1.5, halfLength: 3, height: 0.8 };
  const LAWN = (distance) => ({ scale: 2, halfWidth: 3.5, halfLength: distance / 2, height: 0.8 });
  const flat = () => (enlarged() > 1 ? LAWN(state.ball.distance) : throwing() ? FLOOR : state.size);
  const period = () => (catching ? catching.duration + 0.2 : throwing() ? Flight.period(state.ball.throw, state.ball.distance) : game ? game.duration : G.period(state.path, state.size));
  const centreNow = () => (throwing() ? [0, 0.4 + flat().halfLength, -Flight.EYE_HEIGHT] : game ? Arm.tableCentre(state.size) : G.tableCentre(state.eyeHeight, state.size));

  /** The puck on the table at time t. */
  function puckAt(t) {
    if (state.held) return { position: state.held, velocity: [0, 0] };
    if (!game) return G.puck(state.path, t, state.size);
    const round = game.roundAt(t);
    return round.at(t - round.from);
  }

  /** The puck or the ball as seen from the eyes at time t, also while the puck is held. */
  function pathAt(t, centre) {
    if (throwing()) return ballAt(t).position;
    const { position } = game ? puckAt(t) : G.puck(state.path, t, state.size);
    return G.add(centre, [...position, 0]);
  }

  /** Beginning and end of the path shown: one serve, one throw or one round of the table. */
  function span() {
    if (throwing()) return [0, catching ? catching.end : Flight.duration(state.ball.throw, state.ball.distance)];
    if (!game) return [0, period()];
    const round = game.roundAt(state.time);
    return [round.from, round.from + round.duration - 0.002];
  }

  function tableOutline(centre) {
    const { halfWidth: w, halfLength: l } = flat();
    return [[-w, -l], [w, -l], [w, l], [-w, l]].map(([x, y]) => G.add(centre, [x, y, 0]));
  }

  /** Seconds until the puck changes direction. */
  function untilBounce(velocity) {
    const left = (game ? span()[1] : Infinity) - state.time;
    const longest = Math.min(left, period());
    for (let t = 0.005; t < longest; t += 0.005) {
      const later = puckAt(state.time + t).velocity;
      if (Math.sign(later[0]) !== Math.sign(velocity[0]) || Math.sign(later[1]) !== Math.sign(velocity[1])) return t;
    }
    return Math.max(0, longest);
  }

  const shown = (id) => canvases[id].visible || $("curves").value === id;

  function scene() {
    const centre = centreNow();
    let [point, v] = [null, null];
    if (throwing()) ({ position: point, velocity: v } = ballAt(state.time));
    else {
      const { position, velocity } = puckAt(state.time);
      [point, v] = [G.add(centre, [...position, 0]), [...velocity, 0]];
    }
    const { r } = G.gaze(point);
    return {
      centre, point, velocity: v, r,
      sphere: shown("sphere") ? fanCurves("normal", point, SPHERE_TIME * r) : null,
      tilted: shown("tilted") ? fanCurves($("plane").value, point, TILTED_TIME * r) : null,
    };
  }

  /** The puck's real path ahead, and the one that would look straight and steady. */
  function pathsAhead({ point, velocity }) {
    if (!$("steady").checked || G.norm(velocity) < 1e-9) return { real: null, steady: null };
    const time = throwing() ? span()[1] - state.time : untilBounce(velocity);
    if (time <= 0) return { real: null, steady: null };
    // Drawn just above the table, moved along the line of sight so that it looks the same.
    const lift = (p) => (throwing() ? p : G.scale(p, 0.985));
    const marks = Array.from({ length: Math.floor(time / 0.05) }, (_, i) => (i + 1) * 0.05);
    const straight = (t) => (throwing() ? pathAt(state.time + t) : lift(G.add(point, G.scale(velocity, t))));
    const times = Array.from({ length: 41 }, (_, i) => time * i / 40);
    if (catching) return { real: $("steady").checked ? times.map(straight) : null, steady: belief(marks, straight) };
    return {
      real: (throwing() ? times : [0, time]).map(straight),
      steady: {
        curve: G.geodesic(point, velocity, times).map(lift),
        dots: G.geodesic(point, velocity, marks).map(lift),
        realDots: marks.map(straight),
      },
    };
  }

  /** Where the player expects the ball to go, until the planned catch. */
  function belief(marks, straight) {
    const plan = catching.planAt(state.time);
    const until = plan ? plan.from + plan.time - state.time : 0;
    if (until <= 0) return { curve: [], dots: [], realDots: marks.map(straight) };
    const at = (t) => catching.belief(plan, state.time + t);
    return {
      curve: Array.from({ length: 41 }, (_, i) => at(until * i / 40)),
      dots: marks.filter((t) => t <= until).map(at), realDots: marks.map(straight),
    };
  }

  const number = (v, digits) => v.toFixed(digits).replace("-", "−");

  /** The seeming acceleration, with gravity where there is any. */
  const seemingNow = ({ point, velocity }) => (throwing()
    ? Flight.seemingAcceleration(point, velocity, [0, 0, -Flight.GRAVITY]) : G.illusoryAcceleration(point, velocity));

  function writeNumbers({ point, velocity, r }) {
    const { phi, theta } = G.gaze(point);
    const times = `${number(G.REFERENCE / r, 2)} times that at 1.5 m`;
    const seeming = seemingNow({ point, velocity });
    const speed = G.norm(velocity);
    const strength = G.norm(seeming);
    const outward = strength > 0.05 ? G.dot(seeming, point) / r / strength : 0;
    let where = !speed || strength < 0.05 ? "none" : outward < -0.5 ? "towards the observer" : outward > 0.5 ? "away from the observer" : "mostly across the line of sight";
    if (throwing() && where !== "none") where = `${number(strength, 1)} m/s², ${where}`;
    const wide = 200 * (throwing() ? state.ball.radius : state.size.puckRadius);
    write("real-size", `${number(wide, throwing() ? 1 : 0)} cm`);
    write("real-distance", `${number(r, 2)} m`);
    write("seen-distance", `ln r = ${number(Math.log(r), 2)}`);
    write("seen-size", times);
    write("real-speed", speed ? `${number(speed, 1).replace(".0", "")} m/s` : "still");
    write("seen-speed", !speed ? "still" : throwing() ? `as ${number(speed * G.REFERENCE / r, 1)} m/s at 1.5 m` : times);
    write("seen-pull", where);
    const side = 90 - theta * 180 / Math.PI;
    const down = -phi * 180 / Math.PI;
    write("gaze", `${number(Math.abs(down), 0)}° ${down < 0 ? "up" : "down"}, ${number(Math.abs(side), 0)}° to the ${side < 0 ? "left" : "right"}`);
    write("clock", `${number(state.time, 2)} s`);
  }

  /** Text is replaced only when it changes, because each change costs a new page layout. */
  function write(id, text) {
    if ($(id).textContent !== text) $(id).textContent = text;
  }

  function fit({ element }) {
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    const [w, h] = [Math.round(element.clientWidth * ratio), Math.round(element.clientHeight * ratio)];
    if (element.width !== w || element.height !== h) [element.width, element.height] = [w, h];
    return ratio;
  }

  let whole = {}; // the path that is shown in perceived space and in the chart

  function drawFigures(now) {
    const outline = tableOutline(now.centre);
    for (const id of ["sphere", "tilted"]) {
      if (!canvases[id].visible) continue;
      const ratio = fit(canvases[id]);
      Figures.drawFan(canvases[id].view, {
        ...now[id], point: now.point, outline, limits: boxOf(id), ratio,
        azimuth: rad(state.figureView[0]), elevation: rad(state.figureView[1]),
      });
    }
    const [from, to] = span();
    const at = (t) => pathAt(t, now.centre);
    // The whole path changes only with the setup, not with the puck.
    const key = JSON.stringify([state.setup, state.path, state.ball, state.size, now.centre, from, to, $("expects").value, state.attempt]);
    if (whole.key !== key) {
      const points = Array.from({ length: 321 }, (_, i) => at(from + (to - from) * i / 320));
      whole = { key, points, samples: points.map((p) => G.REFERENCE / G.norm(p)), curves: state.setup === "ball" ? accelerations(from, to) : null };
    }
    // Marks on the stretch behind and ahead of the puck, without the rest of the round.
    const marks = state.held ? [] : Array.from({ length: 16 }, (_, i) => state.time + (i - 7.5) * MARK_STEP)
      .filter((t) => !(game || throwing()) || (t >= from && t <= to)).map(at);
    if (canvases.perceived.visible) {
      const ratio = fit(canvases.perceived);
      Figures.drawPerceived(canvases.perceived.view, {
        size: flat(), centre: now.centre, point: now.point, trail: whole.points, marks, ratio, ball: throwing() ? state.ball.radius : 0, hand: catching ? handTrail() : null,
        azimuth: rad(state.perceivedView[0]), elevation: rad(state.perceivedView[1]),
      });
    }
    if (canvases.chart.visible && !catching) {
      const ratio = fit(canvases.chart);
      if (throwing()) Figures.drawAcceleration(canvases.chart.view, { curves: whole.curves, now: state.time, period: to, ratio });
      else Figures.drawChart(canvases.chart.view, {
        samples: whole.samples, now: state.time - from, period: to - from, ratio,
        held: state.held ? G.REFERENCE / now.r : 0,
      });
    }
  }

  /** Strength of the ball's real and seeming acceleration over its flight. */
  function accelerations(from, to) {
    const moments = Array.from({ length: 321 }, (_, i) => Flight.ball(state.ball.throw, from + (to - from) * i / 320 - 1e-9, state.ball.distance));
    const curve = (name, colour, strength) => ({ name, colour, values: moments.map(({ position, velocity }) => strength(position, velocity)) });
    return [
      curve("Gravity", "#1f6fc4", () => Flight.GRAVITY),
      curve("Added by perception", "#c2185b", (p, v) => G.norm(G.illusoryAcceleration(p, v))),
      curve("Both together", "#12704a", (p, v) => G.norm(seemingNow({ point: p, velocity: v }))),
    ];
  }

  /** The arm at this moment, for the scene and the two drawings of the arm. */
  function armNow(centre) {
    const round = game.roundAt(state.time);
    const t = state.time - round.from;
    const base = Arm.shoulder(state.size);
    const inScene = ([x, y]) => G.add(centre, [x + base[0], y + base[1], Arm.ARM_HEIGHT]);
    return { round, t, base, inScene, angles: round.anglesAt(t), planned: t >= Math.min(round.decided, round.startMoving) };
  }

  function drawArm(now) {
    if (!game) return;
    const { round, base, angles, planned } = armNow(now.centre);
    const fan = Arm.fan(angles, 0.22, 16);
    const plan = planned ? round.plan : null;
    const local = (p) => [p[0] - base[0], p[1] - base[1]];
    if (canvases.above.visible) {
      const [from, to] = span();
      Figures.drawArmAbove(canvases.above.view, {
        size: state.size, angles, fan, plan, malletRadius: Arm.malletRadius(state.size), ratio: fit(canvases.above),
        contact: local(round.contact), target: planned ? local(round.target) : null, puck: local(puckAt(state.time).position),
        course: Array.from({ length: 401 }, (_, i) => local(puckAt(from + (to - from) * i / 400).position)),
      });
    }
    if (canvases.joints.visible) Figures.drawJoints(canvases.joints.view, { angles, fan, plan, ratio: fit(canvases.joints) });
  }

  // --- The player who catches the ball ---

  const inRoom = (p) => p.map((v, i) => v + Catch.SHOULDER[i]);
  const handAt = (t) => inRoom(Arm3D.joints(catching.arm(t)).hand);
  let shapes = null; // drawings that change only with the throw

  /** What the figures of the catch show, worked out once for each throw. */
  function catchShapes() {
    if (shapes) return shapes;
    const step = 0.01;
    const speed = (arm, t) => {
      const [a, b] = [t, t + 0.002].map((u) => Arm3D.joints(arm(u)).hand);
      return G.norm(G.add(a, G.scale(b, -1))) / 0.002;
    };
    const until = Math.ceil((catching.end + 0.3) / step);
    shapes = {
      step, ways: Catch.landscape(catching.name, catching.radius, 2 * Catch.INTERVAL),
      speeds: Array.from({ length: until + 1 }, (_, i) => speed(catching.arm, i * step)),
      plans: catching.plans.map((p) => ({
        from: p.from, at: p.from + p.time, swivel: p.swivel,
        values: Array.from({ length: Math.ceil(p.time / step) + 1 }, (_, i) => speed((t) => Catch.along(p, t), i * step)),
      })),
      hands: Array.from({ length: 81 }, (_, i) => handAt(catching.end * i / 80)),
      marks: Array.from({ length: Math.floor(catching.end / MARK_STEP) }, (_, i) => handAt((i + 1) * MARK_STEP)),
    };
    return shapes;
  }

  const handTrail = () => ({ trail: catchShapes().hands, marks: catchShapes().marks, point: handAt(state.time) });

  function drawCatch() {
    if (!catching) return;
    const plan = catching.planAt(state.time);
    if (canvases.ways.visible && catchShapes().ways) {
      Figures.drawWays(canvases.ways.view, { ways: shapes.ways, plans: shapes.plans, current: plan ? catching.plans.indexOf(plan) : -1, ratio: fit(canvases.ways) });
    }
    if (canvases.pace.visible) {
      const { speeds, step, plans } = catchShapes();
      Figures.drawHandSpeed(canvases.pace.view, { speeds, step, plans, starts: plans.map((p) => p.from), end: catching.end, now: state.time, ratio: fit(canvases.pace) });
    }
    const { caught, end, closest } = catching;
    let text = plan ? "The hand moves to where the player expects the ball." : catching.plans.length && state.time > end ? "" : "The player watches the ball.";
    if (state.time > end) text = caught !== null ? "Caught!" : `Missed. The hand was ${Math.max(1, Math.round(100 * closest.gap))} cm from the right place when it was nearest.`;
    write("outcome", text);
  }

  function catcherInScene() {
    const plan = catching.planAt(state.time);
    const arm = catching.arm(state.time);
    const { elbow, hand } = Arm3D.joints(arm);
    const { caught } = catching;
    const grip = caught === null ? 0 : Math.min(1, Math.max(0, (state.time - caught) / 0.08)) * (catching.radius < 0.06 ? 1 : 0.35);
    const goal = plan && inRoom(Catch.handFor(plan.ball, catching.radius));
    return {
      catcher: [[...Catch.SHOULDER], inRoom(elbow), inRoom(hand), catching.palm(state.time), [grip]],
      reach: plan ? Array.from({ length: 33 }, (_, i) => inRoom(Arm3D.joints(Catch.along(plan, plan.time * i / 32)).hand)) : null,
      spot: goal && plan.ball.position, spotRadius: Math.max(0.05, catching.radius * 1.3),
      spotFacing: goal && G.scale(plan.ball.velocity, 1 / G.norm(plan.ball.velocity)),
    };
  }

  function verdict() {
    if (!game) return;
    const { round, t } = armNow([0, 0, 0]);
    const late = Math.round(100 * (round.expected - round.hitTime)) / 100;
    let text = "Watching the puck.";
    if (t >= round.startMoving) text = "Moving to the predicted place.";
    else if (t >= round.decided) text = "Waiting, because the puck still looks slow.";
    if (t >= round.hitTime && late > 0.01) text = `Missed: the hand comes ${number(late, 2)} s too late.`;
    if (round.struck !== null && late < 0.01 && t >= round.struck) text = round.result === "goal" && t >= round.goalTime ? "Goal!" : "Hit.";
    write("verdict", text);
  }

  function label(view, text, [x, y], ratio, align = "center") {
    view.font = `600 ${14 * ratio}px system-ui, "Segoe UI", Roboto, sans-serif`;
    view.textAlign = align;
    view.textBaseline = "middle";
    view.lineJoin = "round";
    view.lineWidth = 4 * ratio;
    view.strokeStyle = "rgb(10 12 16 / .75)";
    view.strokeText(text, x, y);
    view.fillStyle = "#fff";
    view.fillText(text, x, y);
  }

  function armInScene(now) {
    const { round, inScene, angles, planned } = armNow(now.centre);
    const down = (p) => [p[0], p[1], p[2] - Arm.ARM_HEIGHT + 0.006];
    return {
      arm: [[0, 0], Arm.elbowAt(angles), Arm.hand(angles)].map(inScene),
      reach: planned ? round.plan.map((a) => down(inScene(Arm.hand(a)))) : null,
      spot: planned ? G.add(now.centre, [...round.target, 0.004]) : null,
      spotRadius: state.size.puckRadius * 1.15,
    };
  }

  function drawRoom(now) {
    if (!room || !(canvases.room.visible || canvases.eye.visible)) return;
    const curves = $("curves").value;
    const seeming = seemingNow(now);
    // With the puck, the arrow's length is the perceived size of the seeming acceleration,
    // scaled to fit. The ball's arrows are 6 cm for each m/s^2, but at most 1.5 m, and
    // larger for long throws.
    const moving = G.norm(now.velocity) > 0;
    const arrow = (a) => G.scale(a, throwing() ? enlarged() * Math.min(0.06, 1.5 / G.norm(a)) : 0.13 / now.r);
    const arrows = !game && !catching && $("pull").checked && moving;
    room.update({
      point: now.point, curves: curves === "none" ? [] : now[curves].curves,
      dots: curves === "none" ? [] : now[curves].dots, ...pathsAhead(now),
      pull: arrows && G.norm(seeming) > 0.05 ? arrow(seeming) : null,
      gravity: arrows && throwing() ? arrow([0, 0, -Flight.GRAVITY]) : null,
      ...(game ? armInScene(now) : catching ? catcherInScene() : {}),
    });
    if (canvases.room.visible) {
      const ratio = fit(canvases.room);
      const { view } = canvases.room;
      room.drawRoom(view, rad(state.roomView[0]), rad(state.roomView[1]), state.zoom, ratio);
      const [x, y] = room.inRoom(view, G.scale(now.point, 0.5));
      if (!catching || state.time < catching.end) label(view, `${number(now.r, 2)} m`, [x, y - 14 * ratio], ratio);
    }
    if (canvases.eye.visible) {
      const ratio = fit(canvases.eye);
      room.drawEye(canvases.eye.view, now.point, ratio);
    }
  }

  // --- When to draw ---

  // Drawing at every chance would keep the graphics chip busy all the time and slow
  // down the rest of the computer. So there are at most 30 drawings a second, and
  // fewer when one takes long, which leaves a pause after each.
  const SHORTEST = 1000 / 30; // ms between drawings
  const LONGEST = 1000 / 15;

  let stale = true;
  let last = null;
  let drawn = -Infinity; // when the last drawing began
  let cost = 0; // ms from one drawing until the browser is ready again, smoothed
  let justDrew = false;

  function draw() {
    const now = scene();
    drawRoom(now);
    drawFigures(now);
    drawArm(now);
    drawCatch();
    writeNumbers(now);
    verdict();
    $("time").value = Math.round(1000 * state.time / period());
    $("time").setAttribute("aria-valuetext", `${state.time.toFixed(2)} seconds`);
  }

  function frame(stamp) {
    if (state.playing && last !== null) {
      state.time = (state.time + Math.min(0.1, (stamp - last) / 1000) * state.rate) % period();
      stale = true;
    }
    last = stamp;
    if (justDrew) cost += 0.2 * (Math.min(200, stamp - drawn) - cost);
    justDrew = false;
    const wait = Math.min(LONGEST, Math.max(SHORTEST, 1.5 * cost));
    if (stale && stamp - drawn > wait - 4) { // the screen's own rhythm is not exact
      stale = false;
      justDrew = true;
      drawn = stamp;
      draw();
    }
    requestAnimationFrame(frame);
  }

  const refresh = () => { stale = true; };

  function play(on) {
    if (on) state.held = null;
    state.playing = on;
    $("play").textContent = on ? "Pause" : "Play";
  }

  function arrangeRoom() {
    const above = throwing() ? [0, 2.6, -state.eyeHeight] : centreNow(); // the middle of the room, at table height
    room.arrange(state.eyeHeight, flat(), above, state.setup);
    if (!throwing()) return;
    const [name, distance] = catching ? [catching.name] : [state.ball.throw, state.ball.distance];
    room.placeMachine(Flight.mouth(distance), Flight.launch(name, distance), state.ball.radius);
  }

  function arrange() {
    state.size = G.table(Number($("size").value));
    $("square").textContent = Math.round(15 * state.size.scale);
    game = state.setup === "hit" ? Arm.game(state.size, $("expects").value) : null;
    state.ball = { throw: $("throw").value, radius: Number($("ball").value), distance: Number($("distance").value) };
    const attempt = state.setup === "catch" && JSON.stringify([$("catch-throw").value, $("foresees").value, $("corrects").checked, $("sight").value, state.ball.radius, state.seed]);
    const [error, depth] = $("sight").value.split(" ").map(Number);
    if (attempt !== state.attempt) {
      state.attempt = attempt;
      shapes = null;
      catching = attempt ? Catch.attempt($("catch-throw").value, {
        expects: $("foresees").value, corrects: $("corrects").checked, error, depth, radius: state.ball.radius, seed: state.seed,
      }) : null;
    }
    state.time %= period();
    state.held = null;
    state.eyeHeight = throwing() ? Flight.EYE_HEIGHT - FLOOR.height : game ? Arm.EYE_HEIGHT : Number($("height").value);
    $("height-value").textContent = `${Math.round(100 * $("height").value)} cm`;
    $("dot-step").textContent = dotStep();
    $("floor-width").textContent = 2 * flat().halfWidth;
    $("floor-square").textContent = enlarged() > 1 ? "1 m" : "43 cm";
    if (room) arrangeRoom();
    refresh();
  }

  $("play").addEventListener("click", () => play(!state.playing));
  $("time").addEventListener("input", () => {
    play(false);
    state.time = Math.min(0.9999, $("time").value / 1000) * period();
    state.held = null;
    refresh();
  });
  $("path").addEventListener("change", () => {
    state.path = $("path").value;
    state.time = 0;
    state.held = null;
    refresh();
  });
  $("ball").addEventListener("change", arrange);
  for (const id of ["throw", "distance", "catch-throw", "foresees", "corrects", "sight"]) {
    $(id).addEventListener("change", () => {
      state.time = 0;
      arrange();
    });
  }
  $("again").addEventListener("click", () => {
    state.seed += 1;
    state.time = 0;
    arrange();
    play(true);
  });
  $("rate").addEventListener("change", () => { state.rate = Number($("rate").value); });
  $("height").addEventListener("input", arrange);
  $("size").addEventListener("change", arrange);
  $("expects").addEventListener("change", arrange);

  // The page has two parts, with two setups each. Each setup keeps its own choices. The arm is life-size, so its table is too.
  const PARTS = { table: ["watch", "hit"], air: ["ball", "catch"] };
  const SETUPS = Object.values(PARTS).flat();
  const latest = { table: "watch", air: "ball" }; // to come back to the same setup in each part
  const kept = { hit: { size: "1", curves: "none", view: [-50, 38] }, ball: { size: "2", curves: "tilted", view: [-28, 12] }, catch: { size: "2", curves: "none", view: [-8, 14] }, watch: null };
  function choose(setup) {
    if (setup !== state.setup) {
      kept[state.setup] = { size: $("size").value, curves: $("curves").value, view: state.roomView };
      ({ size: $("size").value, curves: $("curves").value, view: state.roomView } = kept[setup]);
      state.setup = setup;
      state.time = 0;
      state.zoom = 1;
    }
    for (const name of SETUPS) $(`setup-${name}`).setAttribute("aria-pressed", name === setup);
    for (const [part, setups] of Object.entries(PARTS)) {
      const here = setups.includes(setup);
      if (here) latest[part] = setup;
      $(`part-${part}`).setAttribute("aria-pressed", here);
    }
    for (const part of document.querySelectorAll("[data-setup]")) part.hidden = !part.dataset.setup.split(" ").includes(setup);
    arrange();
  }
  /** The address names the setup, so that a link can lead straight to it. */
  function go(setup) {
    choose(setup);
    history.replaceState(null, "", `#${setup}`);
  }
  const named = () => (SETUPS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "watch");
  for (const name of SETUPS) $(`setup-${name}`).addEventListener("click", () => go(name));
  for (const part of Object.keys(PARTS)) $(`part-${part}`).addEventListener("click", () => go(latest[part]));
  window.addEventListener("hashchange", () => choose(named()));
  for (const [id, factor] of [["nearer", 1.25], ["farther", 0.8]]) {
    $(id).addEventListener("click", () => {
      state.zoom = Math.min(4, Math.max(0.5, state.zoom * factor));
      refresh();
    });
  }
  for (const id of ["curves", "steady", "pull", "plane"]) $(id).addEventListener("change", refresh);

  /** Turning by dragging, or with the arrow keys. */
  function turnable(id, name, lowest) {
    const element = $(id);
    if (!element) return;
    const turn = (dx, dy) => {
      const view = state[name];
      view[0] -= dx;
      view[1] = Math.min(89, Math.max(lowest, view[1] + dy));
      refresh();
    };
    element.tabIndex = 0;
    element.addEventListener("pointerdown", (event) => element.setPointerCapture(event.pointerId));
    element.addEventListener("pointermove", (event) => {
      if (element.hasPointerCapture(event.pointerId)) turn(event.movementX * 0.4, event.movementY * 0.4);
    });
    element.addEventListener("keydown", (event) => {
      const step = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, -5], ArrowDown: [0, 5] }[event.key];
      if (!step) return;
      event.preventDefault();
      turn(...step);
    });
  }
  // --- Dragging the puck. This comes first, so that it can keep the scene from turning. ---

  function hold([x, y]) {
    const { halfWidth, halfLength, puckRadius } = state.size;
    const within = (v, most) => Math.min(most, Math.max(-most, v));
    play(false);
    state.held = [within(x, halfWidth - puckRadius), within(y, halfLength - puckRadius)];
    refresh();
  }

  function makePuckDraggable() {
    const { element, view } = canvases.room;
    let offset = null; // from the pointer to the puck, on the table
    const place = (event) => {
      const box = element.getBoundingClientRect();
      const k = element.width / box.width;
      return [(event.clientX - box.left) * k, (event.clientY - box.top) * k];
    };
    const centre = () => centreNow();
    function near(event) {
      if (state.setup !== "watch" || !room) return false;
      const ratio = element.width / element.clientWidth;
      const [x, y] = room.inRoom(view, G.add(centre(), [...puckAt(state.time).position, 0]));
      const [px, py] = place(event);
      return Math.hypot(x - px, y - py) < 26 * ratio;
    }
    element.addEventListener("pointerdown", (event) => {
      if (!near(event)) return;
      const at = room.onTable(view, place(event));
      if (!at) return;
      event.stopImmediatePropagation();
      element.setPointerCapture(event.pointerId);
      const { position } = puckAt(state.time);
      const c = centre();
      offset = [position[0] - (at[0] - c[0]), position[1] - (at[1] - c[1])];
      hold(position);
    });
    element.addEventListener("pointermove", (event) => {
      if (!offset) {
        element.style.cursor = near(event) ? "move" : "";
        return;
      }
      event.stopImmediatePropagation();
      const at = room.onTable(view, place(event));
      const c = centre();
      if (at) hold([at[0] - c[0] + offset[0], at[1] - c[1] + offset[1]]);
    });
    for (const end of ["pointerup", "pointercancel"]) element.addEventListener(end, () => { offset = null; });
    // On a touch screen, dragging the puck must not scroll the page.
    element.addEventListener("touchstart", (event) => { if (near(event.touches[0])) event.preventDefault(); }, { passive: false });
    element.addEventListener("keydown", (event) => {
      const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[event.key];
      if (!step || !event.shiftKey || state.setup !== "watch") return;
      event.preventDefault();
      event.stopImmediatePropagation();
      const { position } = puckAt(state.time);
      hold(position.map((v, i) => v + 0.05 * state.size.scale * step[i]));
    });
  }
  makePuckDraggable();
  turnable("room", "roomView", 4);
  turnable("sphere", "figureView", 0);
  turnable("tilted", "figureView", 0);
  turnable("perceived", "perceivedView", 0);

  const watch = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting } of entries) {
      if (canvases[target.id]) canvases[target.id].visible = isIntersecting;
    }
    refresh();
  });
  const resize = new ResizeObserver(refresh);
  for (const { element } of Object.values(canvases)) {
    watch.observe(element);
    resize.observe(element);
  }

  // A browser may restore earlier choices when the page is reloaded.
  state.path = $("path").value;
  state.rate = Number($("rate").value);
  play(state.playing);
  choose(named());
  requestAnimationFrame(frame);
}
