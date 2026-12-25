// The realistic scene, drawn with three.js: a room, the table, the observer and
// the puck. The egocentre is the origin and z is up, as in geometry.js.
"use strict";

const Room = (() => {
  const OBSERVER_LAYER = 1; // left out of the view through the observer's eyes

  function texture(width, height, repeat, paint) {
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    paint(canvas.getContext("2d"), width, height);
    const map = new THREE.CanvasTexture(canvas);
    map.colorSpace = THREE.SRGBColorSpace;
    map.wrapS = map.wrapT = THREE.RepeatWrapping;
    map.repeat.set(...repeat);
    map.anisotropy = 8;
    return map;
  }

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

  /** Light from a lamp and a window, for reflections in shiny surfaces. */
  function surroundings(renderer) {
    const scene = new THREE.Scene();
    const add = (size, at, colour, strength) => {
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size),
        new THREE.MeshBasicMaterial({ color: new THREE.Color(colour).multiplyScalar(strength), side: THREE.DoubleSide }));
      mesh.position.set(...at);
      scene.add(mesh);
    };
    add([9, 9, 5], [0, 0, 0], "#8d8a86", 1.1);
    add([0.5, 2, 0.05], [0, 0.6, 2.2], "#ffe9c8", 5);
    add([0.05, 3, 1.8], [-4.3, 1, 0.5], "#cfe2ff", 5);
    const generator = new THREE.PMREMGenerator(renderer);
    const map = generator.fromScene(scene, 0.03).texture;
    generator.dispose();
    return map;
  }

  /**
   * Many line segments with a width in pixels. three.js itself draws lines only
   * one pixel wide in most browsers.
   */
  class Ribbons {
    constructor(capacity, colour, width, opacity) {
      const geometry = new THREE.InstancedBufferGeometry();
      geometry.setAttribute("position", new THREE.Float32BufferAttribute(
        [0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0], 3));
      geometry.setIndex([0, 1, 2, 0, 2, 3]);
      this.data = new THREE.InstancedInterleavedBuffer(new Float32Array(capacity * 6), 6, 1);
      this.data.setUsage(THREE.DynamicDrawUsage);
      geometry.setAttribute("from", new THREE.InterleavedBufferAttribute(this.data, 3, 0));
      geometry.setAttribute("to", new THREE.InterleavedBufferAttribute(this.data, 3, 3));
      this.material = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, side: THREE.DoubleSide,
        uniforms: {
          size: { value: new THREE.Vector2(1, 1) }, width: { value: width },
          colour: { value: new THREE.Color(colour) }, opacity: { value: opacity },
        },
        vertexShader: `
          attribute vec3 from; attribute vec3 to;
          uniform vec2 size; uniform float width;
          void main() {
            vec4 a = modelViewMatrix * vec4(from, 1.0), b = modelViewMatrix * vec4(to, 1.0);
            float near = -0.05; // cut off what is behind the camera
            if (a.z > near && b.z > near) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
            if (a.z > near) a = mix(b, a, (near - b.z) / (a.z - b.z));
            if (b.z > near) b = mix(a, b, (near - a.z) / (b.z - a.z));
            a = projectionMatrix * a; b = projectionMatrix * b;
            vec2 along = (b.xy / b.w - a.xy / a.w) * size;
            along = length(along) > 1e-6 ? normalize(along) : vec2(1.0, 0.0);
            vec4 p = position.x < 0.5 ? a : b;
            p.xy += vec2(-along.y, along.x) * position.y * width / size * p.w;
            gl_Position = p;
          }`,
        fragmentShader: `
          uniform vec3 colour; uniform float opacity;
          void main() {
            gl_FragColor = vec4(colour, opacity);
            #include <colorspace_fragment>
          }`,
      });
      this.mesh = new THREE.Mesh(geometry, this.material);
      this.mesh.frustumCulled = false;
    }

    set(curves) {
      const { array } = this.data;
      let n = 0;
      for (const curve of curves) {
        for (let i = 1; i < curve.length && n + 6 <= array.length; i++, n += 6) {
          array.set(curve[i - 1], n);
          array.set(curve[i], n + 3);
        }
      }
      this.mesh.geometry.instanceCount = n / 6;
      this.data.needsUpdate = true;
    }
  }

  function solid(geometry, material, at, parent) {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.set(...at);
    mesh.castShadow = mesh.receiveShadow = true;
    parent.add(mesh);
    return mesh;
  }

  const upright = (geometry) => geometry.rotateX(Math.PI / 2);

  /** A box with rounded edges, standing on its base. */
  function roundedBox(x, y, z, radius) {
    const shape = new THREE.Shape();
    const [a, b] = [x / 2 - radius, y / 2 - radius];
    shape.absarc(a, b, radius, 0, Math.PI / 2);
    shape.absarc(-a, b, radius, Math.PI / 2, Math.PI);
    shape.absarc(-a, -b, radius, Math.PI, 1.5 * Math.PI);
    shape.absarc(a, -b, radius, 1.5 * Math.PI, 2 * Math.PI);
    const bevel = Math.min(0.008, z / 4);
    return new THREE.ExtrudeGeometry(shape, {
      depth: z - 2 * bevel, bevelSize: bevel, bevelThickness: bevel, bevelOffset: -bevel, bevelSegments: 3, curveSegments: 8,
    }).translate(0, 0, bevel);
  }

  /** The table. Its group's origin is the middle of the playing surface. */
  function table({ scale, halfWidth: hw, halfLength: hl, height }, withMallets) {
    const goal = 0.15 * scale; // half its width
    const group = new THREE.Group();
    const rim = new THREE.Group();
    rim.name = "rim";
    group.add(rim);
    const cabinet = new THREE.MeshPhysicalMaterial({ color: "#23262c", roughness: 0.4, clearcoat: 0.7, clearcoatRoughness: 0.2 });
    const rail = new THREE.MeshPhysicalMaterial({ color: "#17191d", roughness: 0.45, clearcoat: 0.4 });
    const metal = new THREE.MeshStandardMaterial({ color: "#c9ced6", metalness: 1, roughness: 0.28 });
    const field = new THREE.MeshPhysicalMaterial({
      map: texture(1024, 2048, [1, 1], playingField), roughness: 0.5, clearcoat: 0.35, clearcoatRoughness: 0.15,
    });
    const surface = solid(new THREE.PlaneGeometry(2 * hw, 2 * hl), field, [0, 0, 0], group);
    surface.castShadow = false;
    const wide = 0.09;
    solid(roundedBox(2 * (hw + wide), 2 * (hl + wide), 0.2, 0.05), cabinet, [0, 0, -0.205], group);
    for (const side of [-1, 1]) {
      solid(roundedBox(wide, 2 * (hl + wide), 0.05, 0.02), rail, [side * (hw + wide / 2), 0, -0.01], rim);
      const end = side * (hl + wide / 2);
      for (const half of [-1, 1]) solid(roundedBox(hw - goal, wide, 0.05, 0.015), rail, [half * (hw + goal) / 2, end, -0.01], rim);
      solid(new THREE.BoxGeometry(2 * goal, 0.004, 0.012), metal, [0, side * hl, 0.034], rim);
      solid(new THREE.BoxGeometry(2 * goal, wide, 0.014), rail, [0, end, 0.033], rim);
      solid(new THREE.BoxGeometry(2 * goal, 0.05, 0.03), new THREE.MeshBasicMaterial({ color: "#050608" }), [0, side * (hl + 0.03), 0.011], rim);
      for (const x of [-1, 1]) {
        const leg = solid(roundedBox(0.1, 0.1, height - 0.2, 0.02), cabinet, [x * (hw - 0.03), side * (hl - 0.12), -height + 0.02], group);
        leg.scale.z = 0.99;
        solid(upright(new THREE.CylinderGeometry(0.045, 0.055, 0.03, 24)), metal, [x * (hw - 0.03), side * (hl - 0.12), -height + 0.015], group);
      }
      if (!withMallets) continue;
      const handle = mallet(side < 0 ? "#1c6fd1" : "#1d9a63", [0, side * 0.93 * scale]);
      handle.scale.setScalar(scale);
      group.add(handle);
    }
    return group;
  }

  function mallet(colour, [x, y]) {
    const profile = [[0, 0], [0.046, 0], [0.048, 0.004], [0.048, 0.018], [0.044, 0.024], [0.022, 0.026],
      [0.016, 0.034], [0.015, 0.052], [0.018, 0.062], [0.012, 0.072], [0, 0.074]].map(([a, b]) => new THREE.Vector2(a, b));
    const mesh = solid(upright(new THREE.LatheGeometry(profile, 40)),
      new THREE.MeshPhysicalMaterial({ color: colour, roughness: 0.3, clearcoat: 0.8 }), [x, y, 0.001], new THREE.Group());
    return mesh;
  }

  /** A limb of fixed length that can be moved, for the arm that hits the puck. */
  function movingLimb(material, length, r1, r2, parent) {
    const group = new THREE.Group();
    solid(upright(new THREE.CylinderGeometry(r2, r1, length, 24)), material, [0, 0, length / 2], group);
    solid(new THREE.SphereGeometry(r1, 24, 16), material, [0, 0, 0], group);
    solid(new THREE.SphereGeometry(r2, 24, 16), material, [0, 0, length], group);
    parent.add(group);
    return (from, to) => {
      const [a, b] = [new THREE.Vector3(...from), new THREE.Vector3(...to)];
      group.position.copy(a);
      group.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), b.sub(a).normalize());
    };
  }

  /** The arm of the 2015 paper, with a mallet. Its joints lie in one horizontal plane. */
  function playingArm(size) {
    const group = new THREE.Group();
    const skin = new THREE.MeshStandardMaterial({ color: "#c68e6c", roughness: 0.6 });
    const shirt = new THREE.MeshStandardMaterial({ color: "#7d2f3c", roughness: 0.85 });
    const upper = movingLimb(shirt, Arm.L1, 0.056, 0.044, group);
    const fore = movingLimb(skin, Arm.L2 - 0.07, 0.041, 0.027, group);
    const fist = solid(new THREE.SphereGeometry(0.044, 24, 16), skin, [0, 0, 0], group);
    fist.scale.set(0.95, 1, 0.75);
    const fingers = Array.from({ length: 4 }, () => solid(new THREE.CapsuleGeometry(0.0095, 0.03, 6, 12), skin, [0, 0, 0], group));
    const held = mallet("#1c6fd1", [0, 0]);
    held.scale.set(size.scale, size.scale, 1);
    group.add(held);
    group.pose = (shoulder, elbow, hand) => {
      upper(shoulder, elbow);
      fore(elbow, hand);
      const along = Math.atan2(hand[1] - elbow[1], hand[0] - elbow[0]);
      const back = (d, side, up) => [
        hand[0] + d * Math.cos(along) - side * Math.sin(along), hand[1] + d * Math.sin(along) + side * Math.cos(along), hand[2] + up];
      fist.position.set(...back(-0.022, 0, 0.004));
      fist.rotation.z = along;
      fingers.forEach((finger, i) => {
        finger.position.set(...back(0.016 - 0.004 * Math.abs(i - 1.5), (i - 1.5) * 0.017, -0.008));
        finger.rotation.set(Math.PI / 2, 0, 0);
      });
      held.position.set(hand[0], hand[1], hand[2] - Arm.ARM_HEIGHT + 0.001);
    };
    return group;
  }

  function limb(material, from, to, r1, r2, parent) {
    const [a, b] = [new THREE.Vector3(...from), new THREE.Vector3(...to)];
    const along = b.clone().sub(a);
    const mesh = solid(new THREE.CylinderGeometry(r2, r1, along.length(), 24), material, a.clone().add(b).multiplyScalar(0.5).toArray(), parent);
    mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), along.normalize());
    solid(new THREE.SphereGeometry(r1, 24, 16), material, from, parent);
    solid(new THREE.SphereGeometry(r2, 24, 16), material, to, parent);
  }

  /**
   * The observer, with the egocentre at the origin. Low eyes mean bent knees. A
   * player sits on a stool, and the right arm is drawn by playingArm().
   */
  function observer(eyeHeight, playing) {
    const group = new THREE.Group();
    const skin = new THREE.MeshStandardMaterial({ color: "#c68e6c", roughness: 0.6 });
    const hair = new THREE.MeshStandardMaterial({ color: "#33261f", roughness: 0.9 });
    const shirt = new THREE.MeshStandardMaterial({ color: "#7d2f3c", roughness: 0.85 });
    const trousers = new THREE.MeshStandardMaterial({ color: "#262d3a", roughness: 0.9 });
    const shoes = new THREE.MeshStandardMaterial({ color: "#d7d4cc", roughness: 0.7 });
    const floor = -(Geometry.table(1).height + eyeHeight);
    const back = -0.085; // the middle of the head lies behind the eyes

    const head = solid(new THREE.SphereGeometry(0.095, 40, 28), skin, [0, back, 0.01], group);
    head.scale.set(0.82, 1, 1.22);
    const cap = solid(new THREE.SphereGeometry(0.1, 40, 20, 0, 7, 0, 1.75), hair, [0, back - 0.014, 0.022], group);
    cap.geometry.rotateX(Math.PI / 2 + 0.35);
    cap.scale.set(0.86, 1, 1.2);
    for (const side of [-1, 1]) {
      const white = new THREE.MeshStandardMaterial({ color: "#f5f3ef", roughness: 0.2 });
      solid(new THREE.SphereGeometry(0.013, 16, 12), white, [side * 0.031, -0.004, 0], group);
      solid(new THREE.SphereGeometry(0.007, 12, 10), hair, [side * 0.031, 0.005, -0.003], group);
      solid(new THREE.SphereGeometry(0.018, 16, 12), skin, [side * 0.079, back, -0.01], group).scale.set(0.5, 1, 1.6);
    }
    limb(skin, [0, 0, -0.028], [0, 0.017, -0.045], 0.008, 0.011, group);
    limb(skin, [0, back - 0.02, -0.08], [0, back - 0.03, -0.19], 0.05, 0.055, group);

    const chest = back - 0.035;
    const profile = [[0, 0], [0.15, 0.01], [0.165, 0.08], [0.15, 0.2], [0.17, 0.34], [0.185, 0.44], [0.15, 0.51], [0.06, 0.55], [0, 0.555]]
      .map(([a, b]) => new THREE.Vector2(a, b));
    const smooth = new THREE.SplineCurve(profile).getPoints(40).map((p) => new THREE.Vector2(Math.max(0, p.x), p.y));
    const torso = solid(upright(new THREE.LatheGeometry(smooth, 48)), shirt, [0, chest, playing ? -0.7 : -0.72], group);
    torso.scale.set(1.08, 0.66, 1);
    if (playing) torso.rotation.x = -0.12;

    if (playing) {
      const wood = new THREE.MeshStandardMaterial({ color: "#8a6238", roughness: 0.6 });
      const seat = -0.78;
      solid(upright(new THREE.CylinderGeometry(0.19, 0.19, 0.035, 40)), wood, [0, chest, seat], group);
      for (let i = 0; i < 4; i++) {
        const a = Math.PI / 4 + i * Math.PI / 2;
        limb(wood, [0.12 * Math.cos(a), chest + 0.12 * Math.sin(a), seat], [0.17 * Math.cos(a), chest + 0.17 * Math.sin(a), floor], 0.014, 0.012, group);
      }
      for (const side of [-1, 1]) {
        const knee = [side * 0.14, chest + 0.4, -0.66];
        limb(trousers, [side * 0.095, chest, -0.69], knee, 0.088, 0.062, group);
        limb(trousers, knee, [side * 0.14, chest + 0.42, floor + 0.08], 0.062, 0.046, group);
        solid(roundedBox(0.09, 0.26, 0.075, 0.04), shoes, [side * 0.14, chest + 0.475, floor], group);
      }
      limb(shirt, [-0.19, chest + 0.05, -0.22], [-0.25, chest, -0.47], 0.055, 0.045, group);
      limb(skin, [-0.25, chest, -0.47], [-0.16, chest + 0.2, -0.585], 0.04, 0.03, group);
      solid(new THREE.SphereGeometry(0.042, 20, 14), skin, [-0.15, chest + 0.235, -0.585], group).scale.set(0.9, 1.2, 0.5);
      group.traverse((part) => part.layers.set(OBSERVER_LAYER));
      return group;
    }

    const hip = Math.max(-0.74, floor + 0.12);
    const [thigh, shin] = [0.42, 0.42];
    const ankle = floor + 0.08;
    const reach = Math.min(hip - ankle, thigh + shin - 0.001);
    const knee = Math.sqrt(thigh ** 2 - (reach / 2) ** 2);
    for (const side of [-1, 1]) {
      const x = side * 0.095;
      limb(trousers, [x, chest, hip], [x + side * 0.02, chest + knee * 0.35 + 0.01, hip - reach / 2], 0.088, 0.062, group);
      limb(trousers, [x + side * 0.02, chest + knee * 0.35 + 0.01, hip - reach / 2], [x + side * 0.02, chest, ankle], 0.062, 0.046, group);
      solid(roundedBox(0.09, 0.26, 0.075, 0.04), shoes, [x + side * 0.02, chest + 0.055, floor], group);
      const shoulder = [side * 0.19, chest, -0.24];
      const elbow = [side * 0.25, chest - 0.03, -0.5];
      const wrist = [side * 0.24, chest + 0.09, -0.7];
      limb(shirt, shoulder, elbow, 0.055, 0.045, group);
      limb(skin, elbow, wrist, 0.04, 0.03, group);
      solid(new THREE.SphereGeometry(0.042, 20, 14), skin, [wrist[0], wrist[1] + 0.03, wrist[2] - 0.045], group).scale.set(0.6, 0.9, 1.25);
    }
    group.traverse((part) => part.layers.set(OBSERVER_LAYER));
    return group;
  }

  /** The room around the table, with the origin on the floor below its middle. */
  function walls() {
    const group = new THREE.Group();
    const floor = solid(new THREE.PlaneGeometry(9, 9),
      new THREE.MeshPhysicalMaterial({ map: texture(1024, 1024, [5, 5], floorboards), roughness: 0.5, clearcoat: 0.25, clearcoatRoughness: 0.4 }),
      [0, 0, 0], group);
    floor.castShadow = false;
    const paint = new THREE.MeshStandardMaterial({ color: "#5d7078", roughness: 0.95 });
    const board = new THREE.MeshStandardMaterial({ color: "#d8d3c8", roughness: 0.7 });
    // One-sided walls: from outside, the camera looks through them.
    for (let i = 0; i < 4; i++) {
      const side = new THREE.Group();
      side.rotation.z = i * Math.PI / 2;
      const wall = solid(upright(new THREE.PlaneGeometry(9, 3.2)), paint, [0, 4.5, 1.6], side);
      wall.castShadow = false;
      const skirting = solid(upright(new THREE.PlaneGeometry(9, 0.12)), board, [0, 4.49, 0.06], side);
      skirting.castShadow = false;
      group.add(side);
    }
    const frame = (x, w, h, colour) => {
      solid(new THREE.BoxGeometry(w + 0.08, 0.03, h + 0.08), new THREE.MeshStandardMaterial({ color: "#1b1c1f", roughness: 0.5 }), [x, 4.47, 1.65], group).castShadow = false;
      solid(new THREE.BoxGeometry(w, 0.034, h), new THREE.MeshStandardMaterial({ color: colour, roughness: 0.9 }), [x, 4.468, 1.65], group).castShadow = false;
    };
    frame(-1.5, 0.7, 0.95, "#c9a15a");
    frame(-0.5, 0.7, 0.95, "#a9b9bd");
    frame(0.5, 0.7, 0.95, "#b5543f");
    return group;
  }

  function arrow(colour) {
    const group = new THREE.Group();
    // Drawn on top of everything, because it often points down through the table.
    const material = new THREE.MeshBasicMaterial({ color: colour, toneMapped: false, depthTest: false, transparent: true });
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 1, 12).translate(0, 0.5, 0), material);
    const head = new THREE.Mesh(new THREE.ConeGeometry(0.028, 0.075, 20).translate(0, -0.0375, 0), material);
    shaft.renderOrder = head.renderOrder = 2;
    group.add(shaft, head);
    group.point = (from, vector) => {
      const length = Geometry.norm(vector);
      group.position.set(...from);
      group.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(...vector).normalize());
      shaft.scale.y = Math.max(0.001, length - 0.07);
      head.position.y = length;
    };
    return group;
  }

  /** Builds the scene. Throws where WebGL is missing. */
  function create() {
    THREE.Object3D.DEFAULT_UP.set(0, 0, 1);
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.autoUpdate = false; // once for both views, in update()
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    renderer.setScissorTest(true);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#20242b");
    scene.environment = surroundings(renderer);

    const place = new THREE.Group(); // moves with the table when the eyes do
    const lamp = new THREE.SpotLight("#ffe8cc", 30, 9, 0.95, 0.6, 2);
    lamp.position.set(0, 0, 2.5);
    lamp.target.position.set(0, 0, 0);
    lamp.castShadow = true;
    lamp.shadow.mapSize.set(2048, 2048);
    lamp.shadow.camera.near = 0.5;
    lamp.shadow.bias = -0.0004;
    lamp.shadow.normalBias = 0.01;
    lamp.shadow.radius = 5;
    const daylight = new THREE.DirectionalLight("#bcd4ff", 1.1);
    daylight.position.set(-4, 1.5, 2.5);
    const fill = new THREE.HemisphereLight("#dfe8f5", "#6a5747", 1.3);
    place.add(fill, lamp, lamp.target, daylight, daylight.target, walls());
    place.children.at(-1).position.z = -Geometry.table(1).height;
    let furniture = null;
    scene.add(place);

    const puck = solid(upright(new THREE.LatheGeometry([[0, 0], [0.038, 0], [0.04, 0.002], [0.04, 0.008], [0.037, 0.0105], [0.029, 0.0105], [0.028, 0.009], [0, 0.009]]
      .map(([a, b]) => new THREE.Vector2(a, b)), 56)),
    new THREE.MeshPhysicalMaterial({ color: "#b00418", roughness: 0.35, clearcoat: 0.5 }), [0, 0, 0], scene);

    const lines = {
      thin: new Ribbons(36 * 60, "#d6f1ff", 0.7, 0.55),
      thick: new Ribbons(4 * 60, "#ffffff", 1.4, 0.95),
      gaze: new Ribbons(1, "#ffffff", 1, 0.5),
      real: new Ribbons(8, "#ff4d63", 1.8, 1),
      steady: new Ribbons(64, "#ffc83d", 2.2, 1),
      reach: new Ribbons(128, "#7dffb0", 2.4, 1),
    };
    for (const part of Object.values(lines)) scene.add(part.mesh);
    lines.gaze.mesh.layers.set(OBSERVER_LAYER);
    const beads = {};
    for (const [name, colour] of [["real", "#ff4d63"], ["steady", "#ffc83d"]]) {
      beads[name] = new THREE.InstancedMesh(new THREE.SphereGeometry(0.011, 14, 10), new THREE.MeshBasicMaterial({ color: colour, toneMapped: false }), 120);
      beads[name].frustumCulled = false;
      scene.add(beads[name]);
    }
    // On the white lines, at equal steps in time. The same dots are in both views and in Figure 6 or 7.
    const fanDots = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), new THREE.MeshBasicMaterial({ color: "#ffffff", toneMapped: false }), 36 * 24);
    fanDots.frustumCulled = false;
    const white = new THREE.Color("#ffffff");
    const fourLines = ["#4fd8ff", "#ffffff", "#ff7ad9", "#b58cff"].map((c) => new THREE.Color(c));
    scene.add(fanDots);
    const spot = new THREE.Mesh(new THREE.TorusGeometry(1, 0.09, 10, 48), new THREE.MeshBasicMaterial({ color: "#ffc83d", toneMapped: false }));
    scene.add(spot);
    let arm = null;
    const pull = arrow("#5ee0a0");
    // Seen from the eyes, the arrow would hide the paths behind it.
    pull.traverse((part) => part.layers.set(OBSERVER_LAYER));
    scene.add(pull);
    let person = null;

    const outside = new THREE.PerspectiveCamera(32, 1, 0.1, 60);
    outside.layers.enable(OBSERVER_LAYER);
    const inside = new THREE.PerspectiveCamera(58, 1, 0.03, 30);
    for (const light of [lamp, daylight, fill]) light.layers.enable(OBSERVER_LAYER);

    function discard(group) {
      group?.removeFromParent();
      group?.traverse((part) => {
        part.geometry?.dispose();
        part.material?.map?.dispose();
        part.material?.dispose();
      });
    }

    function arrange(eyeHeight, size, centre, playing) {
      place.position.set(...centre);
      if (furniture?.scale !== size.scale || furniture.playing !== playing) {
        discard(furniture?.group);
        furniture = { scale: size.scale, playing, group: table(size, !playing) };
        place.add(furniture.group);
        puck.scale.set(size.scale, size.scale, Math.sqrt(size.scale));
        discard(arm);
        arm = playing ? playingArm(size) : null;
        if (arm) scene.add(arm);
      }
      discard(person);
      person = observer(eyeHeight, playing);
      // Eyes level with the table would see only its raised rim, so leave that out.
      place.getObjectByName("rim").traverse((part) => part.layers.set(eyeHeight < 0.1 ? OBSERVER_LAYER : 0));
      scene.add(person);
    }

    function string(name, points) {
      const matrix = new THREE.Matrix4();
      const count = Math.min(points.length, 120);
      for (let i = 0; i < count; i++) beads[name].setMatrixAt(i, matrix.makeTranslation(...points[i]));
      beads[name].count = count;
      beads[name].instanceMatrix.needsUpdate = true;
    }

    /** Dots that all look equally large from the eyes. The four thick lines have larger ones, in a colour each. */
    function dotFan(curves) {
      const matrix = new THREE.Matrix4();
      let n = 0;
      curves.forEach((curve, i) => {
        for (const p of curve.slice(1)) { // the first one is the puck
          const radius = (i % 9 ? 0.003 : 0.0095) * Geometry.norm(p);
          if (n === 36 * 24) return;
          fanDots.setColorAt(n, i % 9 ? white : fourLines[i / 9]);
          fanDots.setMatrixAt(n++, matrix.makeScale(radius, radius, radius).setPosition(...p));
        }
      });
      fanDots.count = n;
      fanDots.instanceMatrix.needsUpdate = true;
      if (fanDots.instanceColor) fanDots.instanceColor.needsUpdate = true;
    }

    /** Moves everything that follows the puck. */
    function update(state) {
      puck.position.set(...state.point);
      renderer.shadowMap.needsUpdate = true;
      const thick = (_, i) => i % 9 === 0;
      lines.thin.set(state.curves.filter((c, i) => !thick(c, i)));
      lines.thick.set(state.curves.filter(thick));
      dotFan(state.dots);
      lines.gaze.set([[[0, 0, 0], state.point]]);
      lines.real.set(state.real ? [state.real] : []);
      lines.steady.set(state.steady ? [state.steady.curve] : []);
      if (arm && state.arm) arm.pose(...state.arm);
      lines.reach.set(state.reach ? [state.reach] : []);
      spot.visible = Boolean(state.spot);
      if (state.spot) {
        spot.position.set(...state.spot);
        spot.scale.setScalar(state.spotRadius);
      }
      string("real", state.steady ? state.steady.realDots : []);
      string("steady", state.steady ? state.steady.dots : []);
      pull.visible = Boolean(state.pull);
      if (state.pull) pull.point(state.point, state.pull);
    }

    /** Draws one view and copies it to a canvas on the page. */
    function draw(view, camera, thickness) {
      const { width, height } = view.canvas;
      const size = renderer.getSize(new THREE.Vector2());
      if (size.x < width || size.y < height) renderer.setSize(Math.max(size.x, width), Math.max(size.y, height), false);
      renderer.setViewport(0, 0, width, height);
      renderer.setScissor(0, 0, width, height);
      for (const part of Object.values(lines)) {
        part.material.uniforms.size.value.set(width, height);
        part.base ??= part.material.uniforms.width.value;
        part.material.uniforms.width.value = part.base * thickness;
      }
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.render(scene, camera);
      const full = renderer.domElement;
      view.drawImage(full, 0, full.height - height, width, height, 0, 0, width, height);
    }

    function drawRoom(view, azimuth, elevation, zoom, ratio) {
      const { scale, playing } = furniture;
      const middle = playing ? [0.05, 0.62 * scale, -0.3] : [0, 0.75 * scale, -0.35];
      const narrow = Math.max(1, 1.25 * view.canvas.height / view.canvas.width);
      const distance = (playing ? 1.5 + 2.7 * scale : 3.1 + 2.6 * scale) * narrow / zoom;
      outside.position.set(
        middle[0] + distance * Math.cos(elevation) * Math.cos(azimuth),
        middle[1] + distance * Math.cos(elevation) * Math.sin(azimuth),
        middle[2] + distance * Math.sin(elevation));
      outside.lookAt(...middle);
      draw(view, outside, ratio);
    }

    function drawEye(view, point, ratio) {
      inside.position.set(0, 0, 0);
      inside.lookAt(...point);
      draw(view, inside, ratio);
    }

    /** Where a point lands on a canvas, for labels. */
    function onScreen(view, camera, point) {
      const p = new THREE.Vector3(...point).project(camera);
      return [(p.x + 1) / 2 * view.canvas.width, (1 - p.y) / 2 * view.canvas.height];
    }

    /** The point on the table's surface that is drawn at a place on the canvas. */
    function onTable(view, [x, y]) {
      const ray = new THREE.Raycaster();
      ray.setFromCamera(new THREE.Vector2(2 * x / view.canvas.width - 1, 1 - 2 * y / view.canvas.height), outside);
      const { origin, direction } = ray.ray;
      const t = (place.position.z - origin.z) / direction.z;
      return t > 0 ? origin.addScaledVector(direction, t).toArray() : null;
    }

    return { arrange, onTable, update, drawRoom, drawEye, inRoom: (view, point) => onScreen(view, outside, point) };
  }

  return { create };
})();
