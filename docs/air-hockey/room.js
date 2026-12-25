// The realistic scene: a room, the table, the observer and the puck. It is built
// and drawn by threepp, in C++ (src/threepp), which is compiled to vendor/threepp-room.js.
// This file paints the floor and the playing field, and hands over what moves.
"use strict";

const Room = (() => {
  const LINES = ["thin", "thick", "gaze", "real", "steady", "reach"]; // as in room.hpp
  const [OUTSIDE, EYE] = [0, 1];
  const SCENERIES = ["watch", "hit", "ball", "catch"];
  const [SEEMING, GRAVITY] = [0, 1];

  /** Random numbers that are the same each time the page is opened. */
  function randomiser(seed) {
    let s = seed;
    return () => (s = (s * 16807) % 2147483647) / 2147483647;
  }

  function floorboards(g, w, h) {
    const random = randomiser(7);
    const board = w / 8;
    for (let i = 0; i < 8; i++) {
      let y = -random() * h / 2;
      while (y < h) {
        const length = h * (0.35 + 0.3 * random());
        g.fillStyle = `hsl(${26 + 5 * random()} ${34 + 8 * random()}% ${27 + 8 * random()}%)`;
        g.fillRect(i * board, y, board, length);
        for (let k = 0; k < 26; k++) {
          g.fillStyle = `rgb(20 10 0 / ${0.05 + 0.08 * random()})`;
          g.fillRect((i + random()) * board, y, 1 + random(), length);
        }
        g.fillStyle = "rgb(0 0 0 / .55)";
        g.fillRect(i * board, y, board, 2);
        y += length;
      }
      g.fillRect(i * board, 0, 2, h);
    }
  }

  function playingField(g, w, h) {
    g.fillStyle = "#17457f";
    g.fillRect(0, 0, w, h);
    const metre = w / 1.05; // the markings grow with the table
    g.fillStyle = "#0c2c56";
    for (let x = 0.0375; x < 1.05; x += 0.0375) {
      for (let y = 0.0375; y < 2.1; y += 0.0375) {
        g.beginPath();
        g.arc(x * metre, y * metre, 1.6, 0, 7);
        g.fill();
      }
    }
    g.lineWidth = 0.012 * metre;
    g.strokeStyle = "#dfe9f5";
    for (const y of [0, h]) {
      g.beginPath();
      g.arc(w / 2, y, 0.26 * metre, 0, 7);
      g.stroke();
    }
    g.beginPath();
    g.arc(w / 2, h / 2, 0.16 * metre, 0, 7);
    g.stroke();
    g.fillStyle = "#e8a3a0";
    g.fillRect(0, h / 2 - 0.006 * metre, w, 0.012 * metre);
  }

  /** Builds the scene. Fails where WebGL is missing. */
  async function create() {
    const canvas = document.createElement("canvas");
    const context = canvas.getContext("webgl2", { alpha: false, antialias: true });
    if (!context) throw new Error("WebGL 2 is missing.");
    const engine = await ThreeppRoom();
    engine.GL.makeContextCurrent(engine.GL.registerContext(context, { majorVersion: 2, minorVersion: 0 }));

    /** Copies numbers to where the C++ code can read them. */
    const buffer = engine._numbers();
    function send(values) {
      engine.HEAPF32.set(values, buffer / 4);
      return buffer;
    }

    function picture(width, height, paint) {
      const drawing = document.createElement("canvas");
      [drawing.width, drawing.height] = [width, height];
      const view = drawing.getContext("2d");
      paint(view, width, height);
      const pixels = engine._malloc(4 * width * height);
      engine.HEAPU8.set(view.getImageData(0, 0, width, height).data, pixels);
      return [pixels, width, height];
    }
    engine._create(...picture(1024, 1024, floorboards), ...picture(1024, 2048, playingField));

    let layout = { scale: 1, setup: "watch" };
    let enlarged = 1; // how much larger the scene is than the room, for long throws

    function arrange(eyeHeight, size, centre, setup) {
      layout = { scale: size.scale, setup };
      engine._arrange(eyeHeight, size.scale, size.halfWidth, size.halfLength, size.height, ...centre, SCENERIES.indexOf(setup),
        Arm.L1, Arm.L2, Arm.ARM_HEIGHT);
    }

    /** The machine that throws the ball. */
    function placeMachine(mouth, direction, ballRadius) {
      enlarged = mouth[1] / Flight.NEAR;
      engine._machine(...mouth, ...direction, ballRadius);
    }

    /** Curves as separate segments: x, y, z of the start and of the end. */
    function line(name, curves) {
      const values = [];
      for (const curve of curves) for (let i = 1; i < curve.length; i++) values.push(...curve[i - 1], ...curve[i]);
      engine._line(LINES.indexOf(name), send(values), values.length / 6);
    }

    /** Moves everything that follows the puck. */
    function update(state) {
      engine._movePuck(...state.point);
      const thick = (_, i) => i % 9 === 0;
      line("thin", state.curves.filter((c, i) => !thick(c, i)));
      line("thick", state.curves.filter(thick));
      line("gaze", [[[0, 0, 0], state.point]]);
      line("real", state.real ? [state.real] : []);
      line("steady", state.steady ? [state.steady.curve] : []);
      line("reach", state.reach ? [state.reach] : []);
      const dots = state.dots.flatMap((curve, i) => curve.slice(1).flatMap((p) => [...p, i])); // the first one is the puck
      engine._fanDots(send(dots), dots.length / 4);
      const beads = state.steady ? [state.steady.realDots, state.steady.dots] : [[], []];
      beads.forEach((points, i) => engine._beads(i, send(points.flat()), points.length));
      if (state.arm) engine._poseArm(send(state.arm.flat()));
      if (state.catcher) engine._poseCatch(send(state.catcher.flat()));
      engine._spot(Boolean(state.spot), ...(state.spot ?? [0, 0, 0]), state.spotRadius ?? 1, ...(state.spotFacing ?? [0, 0, 1]));
      engine._arrow(SEEMING, Boolean(state.pull), ...(state.pull ?? [0, 0, 0]));
      engine._arrow(GRAVITY, Boolean(state.gravity), ...(state.gravity ?? [0, 0, 0]));
    }

    /** Draws one view and copies it to a canvas on the page. */
    function draw(which, view, thickness) {
      const { width, height } = view.canvas;
      if (canvas.width < width || canvas.height < height) {
        [canvas.width, canvas.height] = [Math.max(canvas.width, width), Math.max(canvas.height, height)];
        engine._resize(canvas.width, canvas.height);
      }
      engine._draw(which, width, height, thickness);
      view.drawImage(canvas, 0, canvas.height - height, width, height, 0, 0, width, height);
    }

    function drawRoom(view, azimuth, elevation, zoom, ratio) {
      const { scale, setup } = layout;
      const [middle, away] = {
        watch: [[0, 0.75 * scale, -0.35], 3.1 + 2.6 * scale],
        hit: [[0.05, 0.62 * scale, -0.3], 1.5 + 2.7 * scale],
        ball: [[0, 2.8 * enlarged, 0.75 * enlarged - 0.9], 10.5 * enlarged],
        catch: [[0.05, 0.6, -0.45], 4.9],
      }[setup];
      const narrow = Math.max(1, 1.25 * view.canvas.height / view.canvas.width);
      const distance = away * narrow / zoom;
      engine._aim(OUTSIDE,
        middle[0] + distance * Math.cos(elevation) * Math.cos(azimuth),
        middle[1] + distance * Math.cos(elevation) * Math.sin(azimuth),
        middle[2] + distance * Math.sin(elevation), ...middle);
      draw(OUTSIDE, view, ratio);
    }

    function drawEye(view, point, ratio) {
      engine._aim(EYE, 0, 0, 0, ...point);
      draw(EYE, view, ratio);
    }

    /** Where a point lands on the canvas of the room, for labels. */
    function inRoom(view, point) {
      engine._onScreen(send(point));
      const [x, y] = engine.HEAPF32.subarray(buffer / 4);
      return [(x + 1) / 2 * view.canvas.width, (1 - y) / 2 * view.canvas.height];
    }

    /** The point on the table's surface that is drawn at a place on the canvas. */
    function onTable(view, [x, y]) {
      const hit = engine._onTable(send([2 * x / view.canvas.width - 1, 1 - 2 * y / view.canvas.height]));
      return hit ? [...engine.HEAPF32.subarray(buffer / 4, buffer / 4 + 3)] : null;
    }

    return { arrange, placeMachine, update, drawRoom, drawEye, inRoom, onTable };
  }

  return { create };
})();
