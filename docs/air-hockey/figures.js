// The flat canvases: Figures 6 and 7 in the style of the paper, the table in
// perceived space, and the chart over time.
"use strict";

const Figures = (() => {
  const INK = "#16181d";
  const TABLE = "#1f5fbf";
  const PUCK = "#e01f35";
  const SEEN = "#c2185b";
  const FONT = "system-ui, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif";

  /** Orthographic view of a box, seen from an azimuth and elevation (rad). */
  function projector(view, limits, azimuth, elevation, axisRoom) {
    const { width, height } = view.canvas;
    const [ca, sa, ce, se] = [Math.cos(azimuth), Math.sin(azimuth), Math.cos(elevation), Math.sin(elevation)];
    const right = [-sa, ca, 0];
    const up = [-se * ca, -se * sa, ce];
    const towards = [ce * ca, ce * sa, se];
    const middle = limits.map(([a, b]) => (a + b) / 2);
    const half = limits.map(([a, b]) => (b - a) / 2);
    // The scale fits the box from every side at a usual height, so turning does not change it.
    const flat = Math.hypot(half[0], half[1]);
    const tall = half[2] * Math.cos(0.4) + flat * Math.sin(0.4);
    const k = Math.min((width / 2 - axisRoom) / flat, (height / 2 - axisRoom * 0.7) / tall);
    const x0 = width / 2 - k * Geometry.dot(middle, right);
    const y0 = height / 2 + k * Geometry.dot(middle, up);
    const to = ([x, y, z]) => [x0 + k * (x * right[0] + y * right[1]), y0 - k * (x * up[0] + y * up[1] + z * up[2])];
    return { to, towards, limits, k };
  }

  const layers = new WeakMap();

  /**
   * Copies in the part of a drawing that stays the same while the puck moves. It
   * is painted again only when `key`, the values that it depends on, changes.
   */
  function background(view, key, paint) {
    const { width, height } = view.canvas;
    const wanted = JSON.stringify([width, height, key]);
    let layer = layers.get(view);
    if (layer?.key !== wanted) {
      const canvas = layer?.canvas ?? document.createElement("canvas");
      [canvas.width, canvas.height] = [width, height]; // this also clears it
      layer = { key: wanted, canvas };
      layers.set(view, layer);
      paint(canvas.getContext("2d"));
    }
    view.clearRect(0, 0, width, height);
    view.drawImage(layer.canvas, 0, 0);
  }

  function stroke(view, points, colour, width, closed) {
    view.beginPath();
    trace(view, points);
    if (closed) view.closePath();
    view.strokeStyle = colour;
    view.lineWidth = width;
    view.stroke();
  }

  /** Many curves or dots of one style. One path for all is much faster than one each. */
  function strokeAll(view, curves, colour, width) {
    view.beginPath();
    for (const curve of curves) trace(view, curve);
    view.strokeStyle = colour;
    view.lineWidth = width;
    view.stroke();
  }

  function dotAll(view, points, radius, colour) {
    view.fillStyle = colour;
    view.beginPath();
    for (const p of points) {
      if (!p) continue;
      view.moveTo(p[0] + radius, p[1]);
      view.arc(p[0], p[1], radius, 0, 7);
    }
    view.fill();
  }

  function trace(view, points) {
    let drawing = false;
    for (const p of points) {
      if (!p) drawing = false;
      else if (drawing) view.lineTo(p[0], p[1]);
      else {
        view.moveTo(p[0], p[1]);
        drawing = true;
      }
    }
  }

  /** Grid on the three far sides of the box, and numbers on the near edges. */
  function drawBox(view, box, names, steps, ratio) {
    const { to, towards, limits } = box;
    const far = limits.map((l, i) => l[towards[i] > 0 ? 0 : 1]);
    const near = limits.map((l, i) => l[towards[i] > 0 ? 1 : 0]);
    const ticks = limits.map(([a, b], i) => {
      const list = [];
      for (let v = Math.ceil(a / steps[i] - 1e-9) * steps[i]; v <= b + 1e-9; v += steps[i]) list.push(v);
      return list;
    });
    for (let i = 0; i < 3; i++) {
      for (const j of [0, 1, 2].filter((other) => other !== i)) {
        for (const v of ticks[i]) {
          const ends = limits[j].map((e) => {
            const p = [...far];
            p[i] = v;
            p[j] = e;
            return to(p);
          });
          stroke(view, ends, "#dfe2e6", ratio);
        }
      }
    }
    view.font = `${13 * ratio}px ${FONT}`;
    view.fillStyle = INK;
    view.textAlign = "center";
    view.textBaseline = "middle";
    const centre = to(limits.map(([a, b]) => (a + b) / 2));
    for (let i = 0; i < 3; i++) {
      // Of the parallel edges, take the lowest (x, y) or leftmost (z) one.
      let base = [...near];
      base[2] = limits[2][0];
      if (i === 2) {
        const corners = [[near[0], far[1]], [far[0], near[1]]].map(([x, y]) => [x, y, 0]);
        base = corners.reduce((a, b) => (to(a)[0] < to(b)[0] ? a : b));
      }
      const on = (v) => {
        const p = [...base];
        p[i] = v;
        return to(p);
      };
      const [a, b] = limits[i].map(on);
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      stroke(view, [a, b], "#333", ratio);
      if (length < 60 * ratio) continue; // seen from the end
      let out = [-(b[1] - a[1]) / length, (b[0] - a[0]) / length];
      const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      if (out[0] * (mid[0] - centre[0]) + out[1] * (mid[1] - centre[1]) < 0) out = out.map((v) => -v);
      for (const v of ticks[i]) {
        const p = on(v);
        view.fillText(String(Math.round(v * 100) / 100).replace("-", "−"), p[0] + 16 * ratio * out[0], p[1] + 13 * ratio * out[1]);
      }
      view.font = `italic ${14 * ratio}px ${FONT}`;
      if (i === 2) { // above the top of the axis, clear of the numbers
        const [topX, topY] = on(limits[2][1]);
        view.fillText(names[2], topX, topY - 14 * ratio);
        view.font = `${13 * ratio}px ${FONT}`;
        continue;
      }
      const spare = view.measureText(names[i]).width / 2 + 2 * ratio;
      const x = Math.min(view.canvas.width - spare, Math.max(spare, mid[0] + 48 * ratio * out[0]));
      view.fillText(names[i], x, mid[1] + 33 * ratio * out[1]);
      view.font = `${13 * ratio}px ${FONT}`;
    }
  }

  /** A curve with the parts outside the box left out, as in the paper. */
  function clipped(curve, box) {
    const [[x0, x1], [y0, y1], [z0, z1]] = box.limits.map(([a, b]) => [a - 1e-6, b + 1e-6]);
    const inside = ([x, y, z]) => x >= x0 && x <= x1 && y >= y0 && y <= y1 && z >= z0 && z <= z1;
    return curve.map((p) => (inside(p) ? box.to(p) : null));
  }

  function dot(view, [x, y], radius, colour) {
    view.fillStyle = colour;
    view.beginPath();
    view.arc(x, y, radius, 0, 7);
    view.fill();
  }

  function arrowTo(view, from, to, ratio) {
    const [dx, dy] = [to[0] - from[0], to[1] - from[1]];
    const length = Math.hypot(dx, dy);
    if (length < 4 * ratio) return;
    const [ux, uy] = [dx / length, dy / length];
    const head = Math.min(13 * ratio, length);
    stroke(view, [from, [to[0] - ux * head * 0.8, to[1] - uy * head * 0.8]], "#000", 2.6 * ratio);
    view.fillStyle = "#000";
    view.beginPath();
    view.moveTo(to[0], to[1]);
    for (const side of [1, -1]) {
      view.lineTo(to[0] - ux * head - side * uy * head * 0.4, to[1] - uy * head + side * ux * head * 0.4);
    }
    view.fill();
  }

  /** Figure 6 or 7: 36 geodesics from the puck, with dots at equal times. */
  function drawFan(view, { curves, dots, point, outline, limits, azimuth, elevation, ratio }) {
    const box = projector(view, limits, azimuth, elevation, 48 * ratio);
    background(view, [limits, azimuth, elevation, outline, ratio], (still) => {
      const step = limits[0][1] > 3 ? 2 : 1;
      drawBox(still, box, ["x (m)", "y (m)", "z (m)"], [step, step, step], ratio);
      const corners = clipped(outline, box);
      if (corners.every(Boolean)) {
        stroke(still, corners, TABLE, 1.6 * ratio, true);
        still.fillStyle = "rgb(31 95 191 / .1)";
        still.fill();
      }
    });
    const flat = curves.map((curve) => clipped(curve, box));
    strokeAll(view, flat.filter((_, i) => i % 9), "#000", 0.7 * ratio);
    strokeAll(view, flat.filter((_, i) => i % 9 === 0), "#000", 1.7 * ratio);
    dotAll(view, dots.flatMap((curve) => clipped(curve, box)), 1.5 * ratio, "#000");
    const observer = box.to([0, 0, 0]);
    arrowTo(view, observer, box.to(Geometry.scale(point, 0.55)), ratio);
    dot(view, observer, 6 * ratio, "#000");
    dot(view, box.to(point), 5 * ratio, PUCK);
  }

  /** Place in perceived space: to the right (-theta), into depth (ln r), up (phi). */
  function perceived(point) {
    const { r, theta, phi } = Geometry.gaze(point);
    return [Math.PI / 2 - theta, Math.log(r), phi];
  }


  /** The table or, with a ball, the floor, and what moves above it. */
  function drawPerceived(view, { size, centre, point, trail, marks, ball, hand, azimuth, elevation, ratio }) {
    // Long throws begin further away, and one that goes over the head is steeply above in the end.
    const farthest = ball ? Math.max(2, Math.ceil(2 * Math.log(Geometry.norm(trail[0]))) / 2) : size.scale > 1 ? 2 : 1;
    const highest = !ball ? 0.2 : trail.some((p) => Geometry.gaze(p).phi > 0.9) ? 1.5 : 0.6;
    const box = projector(view, [[-1.5, 1.5], [-1, farthest], [-1.4, highest]], azimuth, elevation, 48 * ratio);
    const { halfWidth: hw, halfLength: hl, puckRadius } = size;
    const on = (x, y) => box.to(perceived(Geometry.add(centre, [x, y, 0])));
    const inside = (p) => !ball || perceived(p).every((v, i) => v >= box.limits[i][0] - 0.05 && v <= box.limits[i][1] + 0.3); // a missed ball leaves the box
    background(view, [size, centre, trail, azimuth, elevation, ratio], (still) => {
      const square = hw / 3.5;
      drawBox(still, box, ["θ (rad)", "ln r", "φ (rad)"], [0.5, 0.5, 0.5], ratio);
      const line = (x0, y0, x1, y1) => Array.from({ length: 41 }, (_, i) => on(x0 + (x1 - x0) * i / 40, y0 + (y1 - y0) * i / 40));
      const edge = [line(-hw, -hl, hw, -hl), line(hw, -hl, hw, hl), line(hw, hl, -hw, hl), line(-hw, hl, -hw, -hl)].flat();
      stroke(still, edge, TABLE, 2 * ratio, true);
      still.fillStyle = "rgb(31 95 191 / .1)";
      still.fill();
      for (let i = 1; i < 7; i++) stroke(still, line(-hw + square * i, -hl, -hw + square * i, hl), "rgb(31 95 191 / .5)", ratio);
      for (let i = 1; i < Math.round(2 * hl / square); i++) stroke(still, line(-hw, -hl + square * i, hw, -hl + square * i), i === 7 && !ball ? "#c8202f" : "rgb(31 95 191 / .5)", (i === 7 && !ball ? 1.8 : 1) * ratio);
      stroke(still, trail.filter(inside).map((p) => box.to(perceived(p))), "rgb(224 31 53 / .55)", 1.4 * ratio);
    });
    dotAll(view, marks.filter(inside).map((p) => box.to(perceived(p))), 2.6 * ratio, "#a3122a");
    if (hand) { // the way of the hand, and where it is
      stroke(view, hand.trail.map((p) => box.to(perceived(p))), "#12704a", 2 * ratio);
      dotAll(view, hand.marks.map((p) => box.to(perceived(p))), 2.6 * ratio, "#12704a");
      dot(view, box.to(perceived(hand.point)), 5 * ratio, "#12704a");
    }
    if (ball && !inside(point)) return;
    if (ball) { // directions and ln r stretch a small ball equally, so it stays round
      const below = Array.from({ length: 21 }, (_, i) => [point[0], point[1], point[2] + (centre[2] - point[2]) * i / 20]);
      stroke(view, below.map((p) => box.to(perceived(p))), "#9aa1ad", ratio);
      dot(view, box.to(perceived(point)), Math.max(3 * ratio, ball / Geometry.norm(point) * box.k), PUCK);
      return;
    }
    const [px, py] = Geometry.add(point, Geometry.scale(centre, -1));
    const ring = Array.from({ length: 49 }, (_, i) => on(px + puckRadius * Math.cos(i * Math.PI / 24), py + puckRadius * Math.sin(i * Math.PI / 24)));
    stroke(view, ring, PUCK, ratio, true);
    view.fillStyle = PUCK;
    view.fill();
  }

  /** Perceived size and speed over one round of the path. */
  function drawChart(view, { samples, now, period, held, ratio }) {
    const { width, height } = view.canvas;
    const [left, right, top, bottom] = [44 * ratio, 12 * ratio, 28 * ratio, 42 * ratio];
    const highest = Math.max(2, Math.ceil(Math.max(...samples) * 2 + 0.2) / 2);
    const x = (t) => left + t / period * (width - left - right);
    const y = (v) => height - bottom - v / highest * (height - top - bottom);
    background(view, [samples, period, ratio], (still) => {
      still.font = `${13 * ratio}px ${FONT}`;
      still.textBaseline = "middle";
      for (let v = 0; v <= highest + 1e-9; v += highest > 3 ? 1 : 0.5) {
        stroke(still, [[left, y(v)], [width - right, y(v)]], v ? "#e6e8eb" : "#333", ratio);
        still.fillStyle = "#555b66";
        still.textAlign = "right";
        still.fillText(`${v}×`, left - 8 * ratio, y(v));
      }
      still.textAlign = "center";
      const step = [0.2, 0.5, 1].find((s) => period / s <= 9) ?? 2;
      for (let t = 0; t <= period + 1e-9; t += step) still.fillText(String(Math.round(t * 10) / 10), x(t), height - bottom + 14 * ratio);
      still.fillText("time (s, real time)", (left + width - right) / 2, height - 10 * ratio);
      stroke(still, [[left, y(1)], [width - right, y(1)]], INK, 2 * ratio);
      stroke(still, samples.map((v, i) => [x(period * i / (samples.length - 1)), y(v)]), SEEN, 2.5 * ratio);
      still.textAlign = "left";
      still.font = `600 ${14 * ratio}px ${FONT}`;
      still.fillStyle = SEEN;
      still.fillText("Perceived", left, 12 * ratio);
      still.fillStyle = INK;
      still.fillText("Real", left + 84 * ratio, 12 * ratio);
    });
    if (held) { // the puck is held in one place
      view.setLineDash([6 * ratio, 5 * ratio]);
      stroke(view, [[left, y(held)], [width - right, y(held)]], SEEN, 1.6 * ratio);
      view.setLineDash([]);
    }
    const at = samples[Math.round(now / period * (samples.length - 1))];
    if (!held) {
      stroke(view, [[x(now), top], [x(now), height - bottom]], "#9aa1ad", ratio);
      dot(view, [x(now), y(1)], 4.5 * ratio, INK);
      dot(view, [x(now), y(at)], 5.5 * ratio, SEEN);
    }
  }

  /** Strength of the ball's acceleration during its flight, in m/s^2. */
  function drawAcceleration(view, { curves, now, period, ratio }) {
    const { width, height } = view.canvas;
    const [left, right, top, bottom] = [44 * ratio, 12 * ratio, 28 * ratio, 42 * ratio];
    const highest = 40;
    const x = (t) => left + t / period * (width - left - right);
    const y = (v) => height - bottom - v / highest * (height - top - bottom);
    background(view, [curves, period, ratio], (still) => {
      still.font = `${13 * ratio}px ${FONT}`;
      still.textBaseline = "middle";
      for (let v = 0; v <= highest; v += 10) {
        stroke(still, [[left, y(v)], [width - right, y(v)]], v ? "#e6e8eb" : "#333", ratio);
        still.fillStyle = "#555b66";
        still.textAlign = "right";
        still.fillText(String(v), left - 8 * ratio, y(v));
      }
      still.textAlign = "center";
      for (let t = 0; t <= period + 1e-9; t += period > 1.5 ? 0.5 : period > 0.7 ? 0.2 : 0.1) still.fillText(String(Math.round(t * 10) / 10), x(t), height - bottom + 14 * ratio);
      still.fillText("time (s, real time)", (left + width - right) / 2, height - 10 * ratio);
      still.textAlign = "left";
      still.font = `600 ${14 * ratio}px ${FONT}`;
      let at = left;
      for (const { name, colour, values } of curves) {
        still.save();
        still.beginPath();
        still.rect(left, top, width - left - right, height - top - bottom + 2 * ratio);
        still.clip();
        stroke(still, values.map((v, i) => [x(period * i / (values.length - 1)), y(v)]), colour, 2.5 * ratio);
        still.restore();
        still.fillStyle = colour;
        still.fillText(name, at, 12 * ratio);
        at += still.measureText(name).width + 18 * ratio;
      }
    });
    if (now > period) return;
    stroke(view, [[x(now), top], [x(now), height - bottom]], "#9aa1ad", ratio);
    for (const { colour, values } of curves) {
      const v = values[Math.round(now / period * (values.length - 1))];
      if (v <= highest) dot(view, [x(now), y(v)], 5 * ratio, colour);
    }
  }

  /** The effort of each way to catch the ball, and what the player planned. */
  function drawWays(view, { ways, plans, current, ratio }) {
    const { width, height } = view.canvas;
    const [left, right, top, bottom] = [58 * ratio, 14 * ratio, 14 * ratio, 48 * ratio];
    const { first, last, lowest, highest, cells } = ways;
    const x = (t) => left + (t - first) / (last - first) * (width - left - right);
    const y = (s) => height - bottom - (s - lowest) / (highest - lowest) * (height - top - bottom);
    background(view, [ways, ratio], (still) => {
      const all = cells.flat().filter((v) => v !== null);
      const least = Math.min(...all);
      const [low, high] = [Math.log(least), Math.log(least * 3)];
      still.fillStyle = "#eceef1";
      still.fillRect(left, top, width - left - right, height - top - bottom);
      const [w, h] = [(width - left - right) / cells.length, (height - top - bottom) / cells[0].length];
      cells.forEach((column, i) => column.forEach((effort, j) => {
        if (effort === null) return;
        const s = Math.min(1, (Math.log(effort) - low) / (high - low)); // from light to dark blue
        still.fillStyle = `rgb(${222 - 205 * s} ${235 - 170 * s} ${247 - 108 * s})`;
        still.fillRect(left + i * w, height - bottom - (j + 1) * h, w + 1, h + 1);
      }));
      still.fillStyle = "#555b66";
      still.font = `${13 * ratio}px ${FONT}`;
      still.textBaseline = "middle";
      still.textAlign = "right";
      for (const degrees of [-30, 0, 30, 60, 90]) still.fillText(`${degrees}°`.replace("-", "−"), left - 8 * ratio, y(degrees * Math.PI / 180));
      still.textAlign = "center";
      const step = [0.01, 0.02, 0.05, 0.1].find((s) => (last - first) / s <= 7) ?? 0.2;
      for (let t = Math.ceil(first / step) * step; t <= last; t += step) still.fillText(t.toFixed(2), x(t), height - bottom + 14 * ratio);
      still.fillText("time of the catch (s after the throw)", (left + width - right) / 2, height - 11 * ratio);
      still.save();
      still.translate(12 * ratio, (top + height - bottom) / 2);
      still.rotate(-Math.PI / 2);
      still.fillText("elbow lifted", 0, 0);
      still.restore();
    });
    const inside = (v, a, b) => Math.min(b, Math.max(a, v));
    const places = plans.map((p) => [inside(x(p.at), left, width - right), inside(y(p.swivel), top, height - bottom)]);
    stroke(view, places, "#8a6100", 1.5 * ratio);
    places.forEach((place, i) => {
      dot(view, place, (i === current ? 9 : 6) * ratio, i === current ? "#ffc83d" : "#8a6100");
      if (i !== current) return;
      view.lineWidth = 1.5 * ratio;
      view.strokeStyle = INK;
      view.beginPath();
      view.arc(...place, 9 * ratio, 0, 7);
      view.stroke();
    });
  }

  /** Speed of the hand, and how each submovement would have gone on. */
  function drawHandSpeed(view, { speeds, step, starts, plans, end, now, ratio }) {
    const { width, height } = view.canvas;
    const [left, right, top, bottom] = [44 * ratio, 14 * ratio, 14 * ratio, 48 * ratio];
    const period = step * (speeds.length - 1);
    const highest = Math.max(1, Math.ceil(2.2 * Math.max(...speeds)) / 2);
    const x = (t) => left + t / period * (width - left - right);
    const y = (v) => height - bottom - v / highest * (height - top - bottom);
    background(view, [speeds, starts, end, ratio], (still) => {
      starts.forEach((from, i) => {
        const to = Math.min(end, starts[i + 1] ?? end);
        still.fillStyle = i % 2 ? "#f3f5f7" : "#e6eaee";
        still.fillRect(x(from), top, x(to) - x(from), height - top - bottom);
      });
      still.font = `${13 * ratio}px ${FONT}`;
      still.textBaseline = "middle";
      for (let v = 0; v <= highest + 1e-9; v += highest > 3 ? 1 : 0.5) {
        stroke(still, [[left, y(v)], [width - right, y(v)]], v ? "#dcdfe3" : "#333", ratio);
        still.fillStyle = "#555b66";
        still.textAlign = "right";
        still.fillText(String(v), left - 8 * ratio, y(v));
      }
      still.textAlign = "center";
      for (let t = 0; t <= period + 1e-9; t += 0.2) still.fillText(String(Math.round(t * 10) / 10), x(t), height - bottom + 14 * ratio);
      still.fillText("time (s after the throw), hand speed in m/s", (left + width - right) / 2, height - 11 * ratio);
      still.save();
      still.beginPath();
      still.rect(left, top, width - left - right, height - top - bottom);
      still.clip();
      for (const { from, values } of plans) stroke(still, values.map((v, i) => [x(from + i * step), y(v)]), "#c39a35", 1.3 * ratio);
      stroke(still, speeds.map((v, i) => [x(i * step), y(v)]), "#12704a", 2.6 * ratio);
      stroke(still, [[x(end), top], [x(end), height - bottom]], PUCK, 1.6 * ratio);
      still.restore();
      for (const from of starts.filter((t) => t < end)) {
        const place = [x(from), y(speeds[Math.round(from / step)] ?? 0)];
        dot(still, place, 5 * ratio, "#12704a");
        dot(still, place, 3 * ratio, "#fff");
      }
    });
    if (now > period) return;
    stroke(view, [[x(now), top], [x(now), height - bottom]], "#9aa1ad", ratio);
    dot(view, [x(now), y(speeds[Math.round(now / step)] ?? 0)], 5 * ratio, "#12704a");
  }

  /** Plain axes for a flat drawing. Returns the function that places a point. */
  function flatAxes(view, [[x0, x1], [y0, y1]], equal, step, names, ratio) {
    const { width, height } = view.canvas;
    view.clearRect(0, 0, width, height);
    const [left, right, top, bottom] = [52 * ratio, 12 * ratio, 12 * ratio, 46 * ratio];
    let [kx, ky] = [(width - left - right) / (x1 - x0), (height - top - bottom) / (y1 - y0)];
    if (equal) kx = ky = Math.min(kx, ky);
    const from = left + (width - left - right - kx * (x1 - x0)) / 2;
    const to = ([x, y]) => [from + (x - x0) * kx, height - bottom - (y - y0) * ky];
    view.font = `${13 * ratio}px ${FONT}`;
    view.textBaseline = "middle";
    view.fillStyle = "#555b66";
    const text = (v) => String(Math.round(v * 100) / 100).replace("-", "−");
    for (let x = Math.ceil(x0 / step - 1e-9) * step; x <= x1 + 1e-9; x += step) {
      stroke(view, [to([x, y0]), to([x, y1])], "#e6e8eb", ratio);
      view.textAlign = "center";
      view.fillText(text(x), to([x, y0])[0], height - bottom + 14 * ratio);
    }
    for (let y = Math.ceil(y0 / step - 1e-9) * step; y <= y1 + 1e-9; y += step) {
      stroke(view, [to([x0, y]), to([x1, y])], "#e6e8eb", ratio);
      view.textAlign = "right";
      view.fillText(text(y), to([x0, y])[0] - 8 * ratio, to([x0, y])[1]);
    }
    view.textAlign = "center";
    view.fillText(names[0], (to([x0, y0])[0] + to([x1, y0])[0]) / 2, height - 12 * ratio);
    view.save();
    view.translate(to([x0, y0])[0] - 42 * ratio, (to([x0, y0])[1] + to([x0, y1])[1]) / 2);
    view.rotate(-Math.PI / 2);
    view.fillText(names[1], 0, 0);
    view.restore();
    view.beginPath();
    view.rect(...to([x0, y1]), kx * (x1 - x0), ky * (y1 - y0));
    view.save();
    view.clip(); // drawings stay inside the axes until the caller restores
    return { to, k: kx };
  }

  const REACH = "#0f7a45";
  const EXPECTED = "#c98a00";

  /** The arm's free motions, with every ninth one thicker. */
  function drawPostures(view, fan, place, ratio) {
    const flat = fan.map((curve) => curve.map(place));
    strokeAll(view, flat.filter((_, i) => i % 9), "#777", 0.6 * ratio);
    strokeAll(view, flat.filter((_, i) => i % 9 === 0), "#777", 1.3 * ratio);
  }

  /** The arm and the near end of the table from above, seen from the shoulder. */
  function drawArmAbove(view, { size, angles, fan, plan, contact, puck, course, target, malletRadius, ratio }) {
    const { to, k } = flatAxes(view, [[-0.75, 0.55], [-0.12, 0.88]], true, 0.2, ["to the right of the shoulder (m)", "ahead (m)"], ratio);
    const near = -Arm.shoulder(size)[1] - size.halfLength;
    const right = size.halfWidth - Arm.SHOULDER[0];
    const left = -size.halfWidth - Arm.SHOULDER[0];
    const corners = [[left, near], [right, near], [right, 9], [left, 9]].map(to);
    stroke(view, corners, TABLE, 2 * ratio, true);
    view.fillStyle = "rgb(31 95 191 / .1)";
    view.fill();
    drawPostures(view, fan, (a) => to(Arm.hand(a)), ratio);
    stroke(view, course.map(to), PUCK, 1.6 * ratio);
    if (target) {
      view.setLineDash([5 * ratio, 4 * ratio]);
      stroke(view, Array.from({ length: 41 }, (_, i) => to([
        target[0] + size.puckRadius * Math.cos(i * Math.PI / 20), target[1] + size.puckRadius * Math.sin(i * Math.PI / 20)])), EXPECTED, 2.4 * ratio);
      view.setLineDash([]);
      stroke(view, plan.map((a) => to(Arm.hand(a))), REACH, 2.6 * ratio);
      dot(view, to(contact), 3.5 * ratio, REACH);
    }
    const [elbow, hand] = [Arm.elbowAt(angles), Arm.hand(angles)];
    view.lineCap = view.lineJoin = "round";
    stroke(view, [[0, 0], elbow, hand].map(to), "rgb(198 142 108 / .85)", 0.06 * k);
    view.lineCap = "butt";
    dot(view, to([0, 0]), 5 * ratio, INK);
    dot(view, to(elbow), 5 * ratio, INK);
    view.globalAlpha = 0.85;
    dot(view, to(hand), malletRadius * k, "#1c6fd1");
    view.globalAlpha = 1;
    dot(view, to(puck), size.puckRadius * k, PUCK);
    view.restore();
  }

  /** The same movement as a path through the arm's postures. */
  function drawJoints(view, { angles, fan, plan, ratio }) {
    const degrees = (a) => a.map((v) => v * 180 / Math.PI);
    const { to } = flatAxes(view, [[-30, 110], [20, 160]], true, 20, ["shoulder angle (°)", "elbow angle (°)"], ratio);
    const at = (a) => to(degrees(a));
    drawPostures(view, fan, at, ratio);
    if (plan) {
      view.setLineDash([5 * ratio, 4 * ratio]);
      stroke(view, [at(plan[0]), at(plan.at(-1))], INK, 1.4 * ratio);
      view.setLineDash([]);
      stroke(view, plan.map(at), REACH, 2.6 * ratio);
      dot(view, at(plan[0]), 4 * ratio, INK);
      dot(view, at(plan.at(-1)), 4 * ratio, REACH);
    }
    dot(view, at(angles), 6 * ratio, "#1c6fd1");
    view.restore();
  }

  return { drawFan, drawPerceived, drawChart, drawAcceleration, drawArmAbove, drawJoints, drawWays, drawHandSpeed };
})();
