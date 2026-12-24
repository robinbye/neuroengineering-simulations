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
    path: "bank", time: 0, playing: !matchMedia("(prefers-reduced-motion: reduce)").matches,
    rate: 1 / 3, eyeHeight: 0.8, size: G.table(2), zoom: 1,
    figureView: [-55, 22], roomView: [-32, 24], perceivedView: [-60, 28],
  };
  const canvases = {};
  for (const id of ["room", "eye", "sphere", "tilted", "perceived", "chart"]) {
    canvases[id] = { element: $(id), view: $(id).getContext("2d"), visible: true };
  }
  const rad = (degrees) => degrees * Math.PI / 180;

  let room = null;
  try {
    room = Room.create();
  } catch (error) {
    console.error(error);
    for (const id of ["room", "eye"]) {
      const message = document.createElement("p");
      message.className = "failed";
      message.textContent = "This browser cannot show 3D graphics (WebGL is off or missing). The figures below still work.";
      $(id).replaceWith(message);
      delete canvases[id];
    }
  }

  // --- What to draw ---

  /** Points on 36 geodesics, and dots at equal steps in time. */
  function fanCurves(plane, point, duration) {
    const times = Array.from({ length: STEPS + 1 }, (_, i) => duration * i / STEPS);
    const marks = Array.from({ length: Math.floor(duration / DOT_STEP) + 1 }, (_, i) => i * DOT_STEP);
    const velocities = G.fan(plane, point);
    return {
      curves: velocities.map((v) => G.geodesic(point, v, times)),
      dots: velocities.map((v) => G.geodesic(point, v, marks)),
    };
  }

  /** The box of Figure 6 or 7, in m, large enough for the whole table. */
  function boxOf(id) {
    const half = Math.ceil(4 * state.size.halfLength + 0.8) / 2;
    const shift = id === "tilted" ? 0.4 * half : 0;
    return [[-half, half], [shift - half, shift + half], [-shift - half, half - shift]];
  }

  function tableOutline(centre) {
    const { halfWidth: w, halfLength: l } = state.size;
    return [[-w, -l], [w, -l], [w, l], [-w, l]].map(([x, y]) => G.add(centre, [x, y, 0]));
  }

  /** Seconds until the puck changes direction. */
  function untilBounce(velocity) {
    const period = G.period(state.path, state.size);
    for (let t = 0.005; t < period; t += 0.005) {
      const later = G.puck(state.path, state.time + t, state.size).velocity;
      if (Math.sign(later[0]) !== Math.sign(velocity[0]) || Math.sign(later[1]) !== Math.sign(velocity[1])) return t;
    }
    return period;
  }

  function scene() {
    const centre = G.tableCentre(state.eyeHeight, state.size);
    const { position, velocity } = G.puck(state.path, state.time, state.size);
    const point = G.add(centre, [...position, 0]);
    const v = [...velocity, 0];
    const { r } = G.gaze(point);
    return {
      centre, point, velocity: v, r,
      sphere: fanCurves("normal", point, SPHERE_TIME * r),
      tilted: fanCurves($("plane").value, point, TILTED_TIME * r),
    };
  }

  /** The puck's real path ahead, and the one that would look straight and steady. */
  function pathsAhead({ point, velocity }) {
    if (!$("steady").checked) return { real: null, steady: null };
    const time = untilBounce(velocity);
    // Drawn just above the table, moved along the line of sight so that it looks the same.
    const lift = (p) => G.scale(p, 0.985);
    const marks = Array.from({ length: Math.floor(time / 0.05) }, (_, i) => (i + 1) * 0.05);
    const straight = (t) => lift(G.add(point, G.scale(velocity, t)));
    const times = Array.from({ length: 41 }, (_, i) => time * i / 40);
    return {
      real: [straight(0), straight(time)],
      steady: {
        curve: G.geodesic(point, velocity, times).map(lift),
        dots: G.geodesic(point, velocity, marks).map(lift),
        realDots: marks.map(straight),
      },
    };
  }

  const number = (v, digits) => v.toFixed(digits).replace("-", "−");

  function writeNumbers({ point, velocity, r }) {
    const { phi, theta } = G.gaze(point);
    const times = `${number(G.REFERENCE / r, 2)} times that at 1.5 m`;
    const seeming = G.illusoryAcceleration(point, velocity);
    const outward = G.dot(seeming, point) / r / G.norm(seeming);
    const where = outward < -0.5 ? "towards the observer" : outward > 0.5 ? "away from the observer" : "mostly across the line of sight";
    $("real-size").textContent = `${Math.round(200 * state.size.puckRadius)} cm`;
    $("real-distance").textContent = `${number(r, 2)} m`;
    $("seen-distance").textContent = `ln r = ${number(Math.log(r), 2)}`;
    $("seen-size").textContent = times;
    $("seen-speed").textContent = times;
    $("seen-pull").textContent = where;
    const side = 90 - theta * 180 / Math.PI;
    const down = -phi * 180 / Math.PI;
    $("gaze").textContent = `${number(Math.abs(down), 0)}° down, ${number(Math.abs(side), 0)}° to the ${side < 0 ? "left" : "right"}`;
    $("clock").textContent = `${number(state.time, 2)} s`;
  }

  function fit({ element }) {
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    const [w, h] = [Math.round(element.clientWidth * ratio), Math.round(element.clientHeight * ratio)];
    if (element.width !== w || element.height !== h) [element.width, element.height] = [w, h];
    return ratio;
  }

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
    const period = G.period(state.path, state.size);
    const at = (t) => G.add(now.centre, [...G.puck(state.path, t, state.size).position, 0]);
    const along = (n) => Array.from({ length: n + 1 }, (_, i) => at(period * i / n));
    // Marks on the stretch behind and ahead of the puck, without the rest of the round.
    const marks = Array.from({ length: 16 }, (_, i) => at(state.time + (i - 7.5) * MARK_STEP));
    if (canvases.perceived.visible) {
      const ratio = fit(canvases.perceived);
      Figures.drawPerceived(canvases.perceived.view, {
        size: state.size, centre: now.centre, point: now.point, trail: along(320), marks, ratio,
        azimuth: rad(state.perceivedView[0]), elevation: rad(state.perceivedView[1]),
      });
    }
    if (canvases.chart.visible) {
      const ratio = fit(canvases.chart);
      Figures.drawChart(canvases.chart.view, {
        samples: along(320).map((p) => G.REFERENCE / G.norm(p)), now: state.time, period, ratio,
      });
    }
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

  function drawRoom(now) {
    if (!room || !(canvases.room.visible || canvases.eye.visible)) return;
    const curves = $("curves").value;
    const seeming = G.illusoryAcceleration(now.point, now.velocity);
    room.update({
      point: now.point, curves: curves === "none" ? [] : now[curves].curves, ...pathsAhead(now),
      // The arrow's length is the perceived size of the seeming acceleration, scaled to fit.
      pull: $("pull").checked ? G.scale(seeming, 0.13 / now.r) : null,
    });
    if (canvases.room.visible) {
      const ratio = fit(canvases.room);
      const { view } = canvases.room;
      room.drawRoom(view, rad(state.roomView[0]), rad(state.roomView[1]), state.zoom, ratio);
      const [x, y] = room.inRoom(view, G.scale(now.point, 0.5));
      label(view, `${number(now.r, 2)} m`, [x, y - 14 * ratio], ratio);
    }
    if (canvases.eye.visible) {
      const ratio = fit(canvases.eye);
      room.drawEye(canvases.eye.view, now.point, ratio);
    }
  }

  // --- When to draw ---

  let stale = true;
  let last = null;

  function draw() {
    const now = scene();
    writeNumbers(now);
    drawRoom(now);
    drawFigures(now);
    $("time").value = Math.round(1000 * state.time / G.period(state.path, state.size));
    $("time").setAttribute("aria-valuetext", `${state.time.toFixed(2)} seconds`);
  }

  function frame(stamp) {
    if (state.playing && last !== null) {
      state.time = (state.time + Math.min(0.1, (stamp - last) / 1000) * state.rate) % G.period(state.path, state.size);
      stale = true;
    }
    last = stamp;
    if (stale) {
      stale = false;
      draw();
    }
    requestAnimationFrame(frame);
  }

  const refresh = () => { stale = true; };

  function play(on) {
    state.playing = on;
    $("play").textContent = on ? "Pause" : "Play";
  }

  function arrange() {
    state.size = G.table(Number($("size").value));
    $("square").textContent = Math.round(15 * state.size.scale);
    state.time %= G.period(state.path, state.size);
    state.eyeHeight = Number($("height").value);
    $("height-value").textContent = `${Math.round(100 * state.eyeHeight)} cm`;
    room?.arrange(state.eyeHeight, state.size);
    refresh();
  }

  $("play").addEventListener("click", () => play(!state.playing));
  $("time").addEventListener("input", () => {
    play(false);
    state.time = Math.min(0.9999, $("time").value / 1000) * G.period(state.path, state.size);
    refresh();
  });
  $("path").addEventListener("change", () => {
    state.path = $("path").value;
    state.time = 0;
    refresh();
  });
  $("rate").addEventListener("change", () => { state.rate = Number($("rate").value); });
  $("height").addEventListener("input", arrange);
  $("size").addEventListener("change", arrange);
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
  turnable("room", "roomView", 4);
  turnable("sphere", "figureView", 0);
  turnable("tilted", "figureView", 0);
  turnable("perceived", "perceivedView", 0);

  const watch = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting } of entries) canvases[target.id].visible = isIntersecting;
    refresh();
  });
  const resize = new ResizeObserver(refresh);
  for (const { element } of Object.values(canvases)) {
    watch.observe(element);
    resize.observe(element);
  }

  $("dot-step").textContent = DOT_STEP;
  // A browser may restore earlier choices when the page is reloaded.
  state.path = $("path").value;
  state.rate = Number($("rate").value);
  play(state.playing);
  arrange();
  requestAnimationFrame(frame);
}
