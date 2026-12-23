// Draws the curves in figures.js as 3D figures that can be turned.
"use strict";

// Azimuth and elevation in Matplotlib's convention, in degrees. "Top" stays just
// short of 90, where the direction that is up on the screen is undefined.
const VIEWS = [["Front", [-90, 0]], ["Side", [0, 0]], ["Top", [-90, 89.9]]];
const PAPER_VIEW = [-127.5, 30];
const METRES = {
  axes: ["<i>x</i> (m)", "<i>y</i> (m)", "<i>z</i> (m)"],
  ticks: [2, 2, 2],
  projection: "orthographic",
};
const FIGURES = [
  { id: "sphere", panels: ["sphere-a", "sphere-b"], view: PAPER_VIEW, box: [1, 1, 1], ...METRES },
  { id: "tilted", panels: ["tilted-a", "tilted-b"], view: PAPER_VIEW, box: [1.15, 0.72, 1.15], ...METRES },
  {
    id: "arm", panels: ["perceived"], view: [-88.67, 34.5], box: [2, 0.68, 0.68],
    axes: ["<i>θ</i> (rad)", "<i>φ</i> (rad)", "ln <i>r</i> (<i>r</i> in m)"],
    ticks: [0.2, 0.2, 0.5], projection: "perspective", fullSizeFrom: 560,
  },
];
const DISTANCE = 2.2;

function camera(view, projection) {
  const [azimuth, elevation] = view.map((degrees) => degrees * Math.PI / 180);
  return {
    eye: {
      x: DISTANCE * Math.cos(elevation) * Math.cos(azimuth),
      y: DISTANCE * Math.cos(elevation) * Math.sin(azimuth),
      z: DISTANCE * Math.sin(elevation),
    },
    up: { x: 0, y: 0, z: 1 },
    center: { x: 0, y: 0, z: 0 },
    projection: { type: projection },
  };
}

function line(xyz, colour, width) {
  const [x, y, z] = xyz;
  return { type: "scatter3d", mode: "lines", x, y, z, line: { color: colour, width }, hoverinfo: "skip" };
}

function points(list, colour, size, more) {
  const [x, y, z] = [0, 1, 2].map((i) => list.map((p) => p[i]));
  return { type: "scatter3d", mode: "markers", x, y, z, marker: { color: colour, size, line: { width: 0 } }, ...more };
}

function arrow(from, to, colour, width, headSize) {
  const step = to.map((v, i) => v - from[i]);
  return [
    // The shaft stops inside the head, so that it does not blunt the tip.
    line(from.map((v, i) => [v, v + 0.7 * step[i]]), colour, width),
    {
      type: "cone", x: [to[0]], y: [to[1]], z: [to[2]], u: [step[0]], v: [step[1]], w: [step[2]],
      anchor: "tip", sizemode: "absolute", sizeref: headSize, showscale: false,
      colorscale: [[0, colour], [1, colour]], hoverinfo: "skip",
      lighting: { ambient: 1, diffuse: 0, specular: 0 },
    },
  ];
}

function traces(panel) {
  const drawn = panel.lines.map((l) => line(l.xyz, l.colour, 1 + 2 * l.width));
  if (panel.dots) {
    const [x, y, z] = panel.dots.xyz;
    drawn.push({
      type: "scatter3d", mode: "markers", x, y, z, customdata: panel.dots.seconds,
      marker: { color: "#000", size: 1.5, line: { width: 0 } },
      hovertemplate: "after %{customdata} s<br>x %{x:.2f} m<br>y %{y:.2f} m<br>z %{z:.2f} m<extra></extra>",
    });
    drawn.push(points([[0, 0, 0]], "#000", 7, { hovertemplate: "observer<extra></extra>" }));
    drawn.push(...arrow([0, 0, 0], panel.gaze, "#000", 6, 0.8));
  } else {
    const values = "<br>θ %{x:.3f} rad<br>φ %{y:.3f} rad<br>r %{customdata:.3f} m<extra></extra>";
    const spot = (p, name, colour) => points([p], colour, 8, {
      customdata: [Math.exp(p[2])], hovertemplate: name + values,
    });
    drawn.push(spot(panel.hands[0], "hand at the start", "#000"));
    drawn.push(spot(panel.hands[1], "second hand position", "#999"));
    const shoulder = spot(panel.shoulder, "shoulder", "#f0f");
    shoulder.marker.symbol = "diamond";
    shoulder.marker.size = 6;
    drawn.push(shoulder);
    for (const a of panel.arrows) drawn.push(...arrow(a.from, a.to, a.colour, 5.4, 0.08));
  }
  return drawn;
}

function layout(figure, panel, aspect) {
  const axis = (i) => ({
    title: { text: figure.axes[i], font: { size: 14 } }, range: panel.limits[i], autorange: false,
    dtick: figure.ticks[i], tickfont: { size: 12 }, gridcolor: "#ddd", linecolor: "#333",
    zeroline: false, showbackground: false, showspikes: false,
  });
  const label = ([x, y, z], text, ax, ay) => ({
    x, y, z, text, ax, ay, arrowhead: 0, arrowwidth: 1, arrowcolor: "#333", standoff: 5, font: { size: 14 },
  });
  return {
    margin: { l: 0, r: 0, t: 0, b: 0 }, showlegend: false, font: { color: "#16181d" },
    hoverlabel: { bgcolor: "#fff", bordercolor: "#333", font: { size: 13 } },
    scene: {
      xaxis: axis(0), yaxis: axis(1), zaxis: axis(2), dragmode: "turntable",
      aspectmode: "manual", aspectratio: aspect, camera: camera(figure.view, figure.projection),
      annotations: panel.hands
        ? [label(panel.hands[0], "hand", -90, 60), label(panel.shoulder, "shoulder", 30, -30)] : [],
    },
  };
}

function setUp(figure) {
  const plots = figure.panels.map((id) => document.getElementById(id));
  const controls = document.querySelector(`#${figure.id} .controls`);
  // A wide figure is drawn smaller on a narrow screen.
  const fit = Math.min(1, plots[0].clientWidth / (figure.fullSizeFrom ?? 1));
  let zoom = 1;

  const scaled = () => {
    const [x, y, z] = figure.box.map((side) => side * zoom * fit);
    return { x, y, z };
  };
  const all = (change) => plots.forEach((plot) => Plotly.relayout(plot, change));
  const button = (text, action, name) => {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = text;
    if (name) b.setAttribute("aria-label", name);
    b.addEventListener("click", action);
    controls.append(b);
  };
  const look = (view) => all({ "scene.camera": camera(view, figure.projection) });
  const magnify = (factor) => {
    zoom = Math.min(6, Math.max(0.4, zoom * factor));
    all({ "scene.aspectratio": scaled() });
  };

  button("As published", () => {
    zoom = 1;
    all({ "scene.aspectratio": scaled(), "scene.camera": camera(figure.view, figure.projection) });
  });
  for (const [name, view] of VIEWS) button(name, () => look(view));
  button("+", () => magnify(1.25), "Zoom in");
  button("−", () => magnify(0.8), "Zoom out");

  let together = null;
  if (plots.length > 1) {
    const label = document.createElement("label");
    together = document.createElement("input");
    together.type = "checkbox";
    together.checked = true;
    together.id = `${figure.id}-together`;
    label.append(together, "Turn (a) and (b) together");
    controls.append(label);
  }

  plots.forEach((plot, i) => {
    const panel = window.FIGURES[figure.panels[i]];
    // Keep the wheel from Plotly, so that it scrolls the page and nobody gets
    // stuck on a figure.
    plot.addEventListener("wheel", (event) => event.stopPropagation(), { capture: true, passive: true });
    Plotly.newPlot(plot, traces(panel), layout(figure, panel, scaled()), {
      responsive: true, scrollZoom: false, displaylogo: false, displayModeBar: false,
    });
    if (!together) return;
    const follow = (event) => {
      const moved = event["scene.camera"];
      if (!moved || !together.checked || !plot.matches(":hover, :active")) return;
      plots.forEach((other) => {
        if (other !== plot) Plotly.relayout(other, { "scene.camera": structuredClone(moved) });
      });
    };
    plot.on("plotly_relayouting", follow);
    plot.on("plotly_relayout", follow);
  });
}

function webglWorks() {
  const context = document.createElement("canvas").getContext("webgl");
  context?.getExtension("WEBGL_lose_context")?.loseContext();
  return Boolean(context);
}

if (webglWorks()) {
  FIGURES.forEach(setUp);
} else {
  for (const plot of document.querySelectorAll(".plot")) {
    plot.classList.add("failed");
    plot.textContent = "This browser cannot show 3D graphics (WebGL is off or missing).";
  }
}
