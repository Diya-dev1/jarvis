// MySystem live 3D character. Built into live3d.js with esbuild (three + three-vrm).
// The app sends its state with window.feed({...}); everything else moves on its own.
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setClearColor(0x000000, 0);
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(22, 1, 0.1, 30);
const key = new THREE.DirectionalLight(0xffffff, 2.3);
key.position.set(-0.6, 1.2, 1.4);
scene.add(key);
const rim = new THREE.DirectionalLight(0x9fe9ff, 1.4);
rim.position.set(0.8, 0.8, -1.2);
scene.add(rim);
scene.add(new THREE.HemisphereLight(0xd6f3ff, 0x1d4f7a, 0.9));

// a soft glow behind the character, in the ring colour
function glowTexture() {
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const x = c.getContext("2d"), g = x.createRadialGradient(128, 128, 0, 128, 128, 128);
  g.addColorStop(0, "rgba(255,255,255,0.9)");
  g.addColorStop(0.35, "rgba(255,255,255,0.35)");
  g.addColorStop(1, "rgba(255,255,255,0)");
  x.fillStyle = g;
  x.fillRect(0, 0, 256, 256);
  return new THREE.CanvasTexture(c);
}
const glow = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 2.6),
  new THREE.MeshBasicMaterial({ map: glowTexture(), transparent: true, depthWrite: false,
                                color: 0x29d3ff, opacity: 0.35 }));
glow.position.set(0, 1.2, -0.6);
scene.add(glow);

let vrm = null, sign = 1, rest = {}, hipsRest = null, frame = { low: 0.75, high: 1.7 }, armRest = 0;
const look = new THREE.Object3D();
scene.add(look);
const input = { state: "idle", level: 0, move: "", since: 99, called: 99, colour: "#29d3ff",
                full: false, emotion: "neutral", felt: 99 };
window.feed = (data) => {
  const full = input.full;
  Object.assign(input, data);
  glow.material.color.set(input.colour);
  if (full !== input.full) aim();
};

function recolour(tex, rgb) {
  const img = tex.image, c = document.createElement("canvas");
  c.width = img.width; c.height = img.height;
  const x = c.getContext("2d");
  x.drawImage(img, 0, 0);
  const d = x.getImageData(0, 0, c.width, c.height), a = d.data;
  const lum = i => 0.3 * a[i] + 0.59 * a[i + 1] + 0.11 * a[i + 2];
  let sum = 0, n = 0;
  for (let i = 0; i < a.length; i += 4) if (a[i + 3] > 128) { sum += lum(i); n++; }
  const mean = sum / Math.max(n, 1) || 1;
  for (let i = 0; i < a.length; i += 4) {
    const k = Math.pow(lum(i) / mean, 0.75);
    for (let j = 0; j < 3; j++) a[i + j] = Math.min(255, rgb[j] * k);
  }
  x.putImageData(d, 0, 0);
  const t = tex.clone();
  t.source = new THREE.Source(c);
  t.needsUpdate = true;
  return t;
}

function headset(colour) {
  const g = new THREE.Group();
  const dark = new THREE.MeshStandardMaterial({ color: 0x1b222c, roughness: 0.45, metalness: 0.3 });
  const glow = new THREE.MeshBasicMaterial({ color: colour });
  const add = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; };
  add(new THREE.TorusGeometry(0.118, 0.009, 12, 48, Math.PI), dark, 0, 0.075, 0).scale.y = 1.18;
  for (const side of [-1, 1]) {
    add(new THREE.CylinderGeometry(0.034, 0.034, 0.028, 32), dark, side * 0.118, 0.06, 0).rotation.z = Math.PI / 2;
    add(new THREE.TorusGeometry(0.022, 0.004, 8, 32), glow, side * 0.134, 0.06, 0).rotation.y = Math.PI / 2;
  }
  const f = sign === 1 ? -1 : 1;  // the mic sits in front of the mouth
  const mic = new THREE.CatmullRomCurve3([new THREE.Vector3(f * 0.118, 0.05, 0.01 * f),
    new THREE.Vector3(f * 0.1, 0.0, 0.085 * f), new THREE.Vector3(f * 0.045, 0.005, 0.11 * f)]);
  g.add(new THREE.Mesh(new THREE.TubeGeometry(mic, 24, 0.0045, 8), dark));
  add(new THREE.SphereGeometry(0.011, 16, 16), glow, f * 0.045, 0.005, 0.11 * f);
  vrm.humanoid.getRawBoneNode("head").add(g);
}

function style(s) {
  const done = new Set();
  vrm.scene.traverse(o => {
    for (const m of [].concat(o.material || [])) {
      if (done.has(m) || m.isOutline) continue;
      done.add(m);
      const rgb = /HAIR/i.test(m.name) ? s.hair : /Tops/i.test(m.name) ? s.cloth : null;
      if (!rgb || !m.map) continue;
      m.map = recolour(m.map, rgb);
      if (m.shadeMultiplyTexture) m.shadeMultiplyTexture = m.map;
      if (m.color) m.color.setRGB(1, 1, 1);
      if (m.shadeColorFactor) m.shadeColorFactor.setRGB(0.55, 0.55, 0.62);
      m.needsUpdate = true;
    }
  });
  if (s.set) headset(s.set);
}

const BONES = ["hips", "spine", "chest", "upperChest", "neck", "head", "leftShoulder", "rightShoulder",
  "leftUpperArm", "rightUpperArm", "leftLowerArm", "rightLowerArm", "leftHand", "rightHand"];

// ---------- any rigless model (for example from Meshy): give it a skeleton ----------
function segmentDistance(p, a, b) {
  const ab = b.clone().sub(a), t = Math.max(0, Math.min(1, p.clone().sub(a).dot(ab) / ab.lengthSq()));
  return p.distanceTo(a.clone().addScaledVector(ab, t));
}

async function loadGeneric(url) {
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const gltf = await loader.loadAsync(url);
  let source = null;
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse(o => { if (o.isMesh && !source) source = o; });
  const geo = source.geometry.clone();
  geo.applyMatrix4(source.matrixWorld);
  geo.computeBoundingBox();
  const box = geo.boundingBox, size = box.getSize(new THREE.Vector3());
  const scale = 1.6 / size.y;  // about a person's height, in metres
  geo.translate(-(box.min.x + box.max.x) / 2, -box.min.y, -(box.min.z + box.max.z) / 2);
  geo.scale(scale, scale, scale);
  const H = 1.6, pos = geo.attributes.position, n = pos.count, v = new THREE.Vector3();
  // hands are the points furthest to each side, between waist and shoulder height
  let left = new THREE.Vector3(), right = new THREE.Vector3();
  for (let i = 0; i < n; i++) {
    v.fromBufferAttribute(pos, i);
    if (v.y < 0.4 * H || v.y > 0.78 * H) continue;
    if (v.x > left.x) left.copy(v);
    if (v.x < right.x) right.copy(v);
  }
  const J = {
    hips: new THREE.Vector3(0, 0.53 * H, 0), spine: new THREE.Vector3(0, 0.61 * H, 0),
    chest: new THREE.Vector3(0, 0.70 * H, 0), neck: new THREE.Vector3(0, 0.81 * H, 0),
    head: new THREE.Vector3(0, 0.85 * H, 0),
    leftUpperArm: new THREE.Vector3(0.085 * H, 0.795 * H, 0), rightUpperArm: new THREE.Vector3(-0.085 * H, 0.795 * H, 0),
  };
  // how far forward the arms are: hair hangs behind them, so take the front cluster
  const depths = [];
  const lh0 = left.clone().setZ(0), sh0 = new THREE.Vector3(0.085 * H, 0.795 * H, 0);
  for (let i = 0; i < n; i += 3) {
    v.fromBufferAttribute(pos, i);
    if (v.x > 0 && v.z > -0.03 && segmentDistance(v.clone().setZ(0), sh0, lh0) < 0.04 * H) depths.push(v.z);
  }
  depths.sort((a, b) => a - b);
  const armZ = depths.length ? depths[Math.floor(depths.length / 2)] : 0;
  for (const k of ["leftUpperArm", "rightUpperArm"]) J[k].z = armZ;
  const lh = left.clone().setZ(armZ), rh = right.clone().setZ(armZ);
  J.leftLowerArm = J.leftUpperArm.clone().lerp(lh, 0.47);
  J.rightLowerArm = J.rightUpperArm.clone().lerp(rh, 0.47);
  J.leftHand = J.leftUpperArm.clone().lerp(lh, 0.86);
  J.rightHand = J.rightUpperArm.clone().lerp(rh, 0.86);
  const tip = { leftHand: lh, rightHand: rh };
  armRest = Math.atan2(J.leftUpperArm.y - lh.y, lh.x - J.leftUpperArm.x);
  const parent = { spine: "hips", chest: "spine", neck: "chest", head: "neck", leftUpperArm: "chest",
    rightUpperArm: "chest", leftLowerArm: "leftUpperArm", rightLowerArm: "rightUpperArm",
    leftHand: "leftLowerArm", rightHand: "rightLowerArm" };
  const names = Object.keys(J), bones = {};
  for (const name of names) { bones[name] = new THREE.Bone(); bones[name].name = name; }
  for (const name of names) {
    const b = bones[name], p = parent[name];
    if (p) { bones[p].add(b); b.position.copy(J[name]).sub(J[p]); } else b.position.copy(J[name]);
  }
  // skin weights: arms by distance to the arm, the body by height, softly blended
  const index = names.reduce((m, k, i) => (m[k] = i, m), {});
  const si = new Uint16Array(n * 4), sw = new Float32Array(n * 4);
  const smooth = (x, a, b) => Math.max(0, Math.min(1, (x - a) / (b - a)));
  for (let i = 0; i < n; i++) {
    v.fromBufferAttribute(pos, i);
    const w = {};
    const y = v.y;
    const hb = smooth(y, 0.80 * H, 0.84 * H) * (v.distanceTo(J.head) < 0.16 * H || v.z > -0.02 ? 1 : 0.35);
    const nk = smooth(y, 0.76 * H, 0.80 * H) * (1 - hb);
    const ch = smooth(y, 0.64 * H, 0.70 * H) * (1 - smooth(y, 0.76 * H, 0.80 * H));
    const sp = smooth(y, 0.56 * H, 0.61 * H) * (1 - smooth(y, 0.64 * H, 0.70 * H));
    const hp = 1 - smooth(y, 0.56 * H, 0.61 * H);
    w.head = hb; w.neck = nk; w.chest = ch; w.spine = sp; w.hips = hp;
    // Arms stay with the chest: guessing arm weights on a scanned dress stretches the
    // sleeves, so this kind of model moves its body, head and hips instead.
    for (const side of window.genericArms ? ["left", "right"] : []) {
      const sx = side === "left" ? 1 : -1;
      if (v.x * sx < 0.055 * H || v.z < armZ - 0.06 * H) continue;
      const up = segmentDistance(v, J[side + "UpperArm"], J[side + "LowerArm"]);
      const low = segmentDistance(v, J[side + "LowerArm"], J[side + "Hand"]);
      const hand = segmentDistance(v, J[side + "Hand"], tip[side + "Hand"]);
      const best = Math.min(up, low, hand), reach = 0.055 * H;
      if (best > reach) continue;
      const k = 1 - smooth(best, reach * 0.6, reach) ;
      const total = w.head + w.neck + w.chest + w.spine + w.hips;
      for (const key of ["head", "neck", "chest", "spine", "hips"]) w[key] *= (1 - k);
      const part = best === hand ? "Hand" : best === low ? "LowerArm" : "UpperArm";
      w[side + part] = (w[side + part] || 0) + k * Math.max(total, 1);
      // soft elbow: share with the neighbour along the arm
      if (part === "LowerArm" && up < reach * 1.2) w[side + "UpperArm"] = (w[side + "UpperArm"] || 0) + 0.3 * k;
    }
    const top = Object.entries(w).filter(e => e[1] > 0.001).sort((a, b) => b[1] - a[1]).slice(0, 4);
    const sum = top.reduce((a, e) => a + e[1], 0) || 1;
    top.forEach(([k, val], j) => { si[i * 4 + j] = index[k]; sw[i * 4 + j] = val / sum; });
    if (!top.length) { si[i * 4] = index.hips; sw[i * 4] = 1; }
  }
  geo.setAttribute("skinIndex", new THREE.Uint16BufferAttribute(si, 4));
  geo.setAttribute("skinWeight", new THREE.Float32BufferAttribute(sw, 4));
  const mesh = new THREE.SkinnedMesh(geo, source.material);
  mesh.frustumCulled = false;
  const group = new THREE.Group();
  group.add(bones.hips);
  group.add(mesh);
  group.updateMatrixWorld(true);  // bones must be in place before binding
  mesh.bind(new THREE.Skeleton(names.map(k => bones[k])));
  const values = {};
  window.paintBones = () => {  // test helper: colour each part by the bone that moves it
    const c = new Float32Array(n * 3), col = new THREE.Color();
    for (let i = 0; i < n; i++) { col.setHSL((si[i * 4] * 0.137) % 1, 0.9, 0.5); c.set([col.r, col.g, col.b], i * 3); }
    geo.setAttribute("color", new THREE.Float32BufferAttribute(c, 3));
    mesh.material = new THREE.MeshBasicMaterial({ vertexColors: true });
    const hist = {}, P = new THREE.Vector3();
    for (let i = 0; i < n; i++) {
      P.fromBufferAttribute(pos, i);
      const q = P.clone().setZ(0);
      if (P.x > 0 && segmentDistance(q, J.leftUpperArm, lh) < 0.05) {
        const key = (Math.round(P.z * 40) / 40).toFixed(3); hist[key] = (hist[key] || 0) + 1;
      }
    }
    return { hist, joints: Object.fromEntries(names.map(k => [k, J[k].toArray().map(x => +x.toFixed(3))])), armRest, lh: lh.toArray(), rh: rh.toArray() };
  };
  return {
    generic: true, scene: group, meta: { metaVersion: "1" }, lookAt: null,
    humanoid: { getNormalizedBoneNode: b => bones[b] || null, getRawBoneNode: b => bones[b] || null },
    expressionManager: { getValue: k => values[k] || 0, setValue: (k, x) => { values[k] = x; } },
    update() {},
  };
}

window.load = async (url, styling) => {
  if (/\.glb$/i.test(url)) {
    if (vrm) scene.remove(vrm.scene);
    vrm = await loadGeneric(url);
    sign = -1;
    scene.add(vrm.scene);
    rest = {};
    for (const b of BONES) {
      const node = vrm.humanoid.getNormalizedBoneNode(b);
      if (node) rest[b] = { node, now: new THREE.Quaternion(), mid: new THREE.Quaternion() };
    }
    hipsRest = rest.hips.node.position.clone();
    vrm.scene.updateMatrixWorld(true);
    const head = new THREE.Vector3(), hips = new THREE.Vector3();
    rest.head.node.getWorldPosition(head);
    rest.hips.node.getWorldPosition(hips);
    frame = { head: head.y + 0.05, hips: hips.y };
    aim();
    return "generic";
  }
  armRest = 0;
  const loader = new GLTFLoader();
  loader.register(p => new VRMLoaderPlugin(p));
  const gltf = await loader.loadAsync(url);
  if (vrm) scene.remove(vrm.scene);
  vrm = gltf.userData.vrm;
  VRMUtils.removeUnnecessaryVertices(gltf.scene);
  VRMUtils.rotateVRM0(vrm);
  sign = vrm.meta.metaVersion === "0" ? 1 : -1;
  vrm.scene.traverse(o => { o.frustumCulled = false; });
  scene.add(vrm.scene);
  if (styling && (styling.hair || styling.cloth)) style(styling);
  else if (styling && styling.set) headset(styling.set);
  rest = {};
  for (const b of BONES) {
    const node = vrm.humanoid.getNormalizedBoneNode(b);
    if (node) rest[b] = { node, now: new THREE.Quaternion(), mid: new THREE.Quaternion() };
  }
  hipsRest = rest.hips.node.position.clone();
  if (vrm.lookAt) vrm.lookAt.target = look;
  vrm.update(0);
  vrm.scene.updateMatrixWorld(true);
  const head = new THREE.Vector3(), hips = new THREE.Vector3();
  vrm.humanoid.getRawBoneNode("head").getWorldPosition(head);
  vrm.humanoid.getRawBoneNode("hips").getWorldPosition(hips);
  frame = { head: head.y, hips: hips.y };
  aim();
  return vrm.meta.metaVersion;
};

function aim() {
  if (!vrm) return;
  const w = renderer.domElement.width, h = renderer.domElement.height;
  camera.aspect = w / h;
  const top = frame.head + 0.32;
  const bottom = input.full ? 0 : frame.hips - 0.12;
  const mid = (top + bottom) / 2, span = (top - bottom) * 1.08;
  const dist = span / 2 / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
  camera.position.set(0, mid, dist);
  camera.lookAt(0, mid, 0);
  camera.updateProjectionMatrix();
  glow.position.set(0, frame.head - 0.25, -0.6);
}

function resize() {
  renderer.setSize(window.innerWidth, window.innerHeight);
  aim();
}
window.addEventListener("resize", resize);
resize();

// ---------- motion ----------
const euler = new THREE.Euler(), goal = new THREE.Quaternion();
let pose = {};
function set(bone, x = 0, y = 0, z = 0) { pose[bone] = [x, y, z]; }
function add(bone, x = 0, y = 0, z = 0) {
  const p = pose[bone] || [0, 0, 0];
  pose[bone] = [p[0] + x, p[1] + y, p[2] + z];
}
const face = {};
let energy = 0, blinkAt = 2, blinkUntil = 0, mouthAt = 0, mouth = "aa", mouthSize = 0;
let gaze = new THREE.Vector2(), gazeGoal = new THREE.Vector2(), gazeAt = 1, t = 0, hop = 0, hopMid = 0;
let fidget = "", fidgetAt = 5, fidgetStart = -9;
const ARM_DOWN = 1.22;

function moveAmount(seconds, length) {
  return seconds < length ? Math.sin(Math.min(1, seconds / Math.min(0.35, length / 3)) * Math.PI / 2) *
    Math.min(1, (length - seconds) / 0.35) : 0;
}

function animate(dt) {
  t += dt;
  const st = input.state;
  energy += (input.level - energy) * Math.min(1, dt * (input.level > energy ? 18 : 6));
  pose = {};
  for (const k in face) face[k] = 0;
  const breath = Math.sin(t * 1.6);

  // standing, breathing and shifting weight like a person
  set("hips", 0, Math.sin(t * 0.31) * 0.05, Math.sin(t * 0.5) * 0.035);
  set("spine", breath * 0.012, Math.sin(t * 0.31) * -0.03, Math.sin(t * 0.5) * -0.03);
  set("chest", breath * 0.02, 0, 0);
  set("leftShoulder", 0, 0, -breath * 0.015);
  set("rightShoulder", 0, 0, breath * 0.015);
  set("leftUpperArm", 0, Math.sin(t * 0.7) * 0.04, ARM_DOWN + breath * 0.02);
  set("rightUpperArm", 0, -Math.sin(t * 0.7 + 1) * 0.04, -ARM_DOWN - breath * 0.02);
  set("leftLowerArm", 0, 0, 0.12);
  set("rightLowerArm", 0, 0, -0.12);
  let lift = 0;

  // where the eyes go: around the room, at you while listening
  if (t > gazeAt) {
    gazeGoal.set((Math.random() - 0.5) * 0.9, (Math.random() - 0.4) * 0.35);
    if (st === "listening" || st === "speaking" || Math.random() < 0.4) gazeGoal.set(0, 0);
    gazeAt = t + 0.8 + Math.random() * 2.6;
  }
  if (st === "thinking") gazeGoal.set(0.45, 0.35);
  gaze.lerp(gazeGoal, Math.min(1, dt * 5));
  set("neck", gaze.y * 0.1, gaze.x * 0.18, 0);
  set("head", gaze.y * 0.15, gaze.x * 0.3, Math.sin(t * 0.45) * 0.03);
  look.position.set(camera.position.x + gaze.x * 1.6, camera.position.y + gaze.y * 1.2, camera.position.z);

  if (st === "listening") {
    add("spine", -0.07, 0, 0);
    add("head", -0.04, 0, 0.12);
    face.surprised = 0.12 + energy * 0.2;
  } else if (st === "thinking") {
    add("head", 0.06, 0, -0.14 + Math.sin(t * 1.3) * 0.04);
    add("spine", 0, Math.sin(t * 0.9) * 0.06, 0);
    add("rightUpperArm", -0.35 * sign, 0.45, 0.55);  // hand towards the chin
    add("rightLowerArm", 0, 1.9, -1.35);
    face.ou = 0.15;
    face.relaxed = 0.25;
  } else if (st === "speaking") {
    if (t > mouthAt) {
      mouth = ["aa", "aa", "ih", "ou", "oh", "ee"][Math.floor(Math.random() * 6)];
      mouthAt = t + 0.07 + Math.random() * 0.07;
    }
    mouthSize += (Math.min(1, energy * 1.4) - mouthSize) * Math.min(1, dt * 22);
    face[mouth] = mouthSize * 0.9;
    face.happy = 0.15;
    add("head", -Math.abs(Math.sin(t * 7.5)) * 0.06 * energy, Math.sin(t * 1.7) * 0.06, Math.sin(t * 2.3) * 0.05);
    add("spine", -0.03, Math.sin(t * 1.1) * 0.04, 0);
    const beat = Math.max(0, Math.sin(t * 2.4)) * Math.min(1, energy * 1.6);
    add("rightUpperArm", 0, 0.25 * beat, 0.25 * beat);  // hand gestures while talking
    add("rightLowerArm", 0, 0.9 * beat, -0.6 * beat);
    add("leftLowerArm", 0, -0.3 * beat * Math.abs(Math.sin(t * 1.3)), 0.2 * beat);
  } else if (st === "muted") {
    face.relaxed = 0.4;
    add("head", -0.1, 0, 0);
  }

  // feelings: the face and body show how it feels about what it is saying
  const feel = input.emotion, hold = st === "speaking" ? 1 : Math.max(0, 1 - Math.max(0, input.felt - 6) / 1.5);
  const e = input.felt < 0.4 ? input.felt / 0.4 * hold : hold;
  if (e > 0.01 && feel && feel !== "neutral") {
    if (feel === "happy" || feel === "excited") {
      face.happy = Math.max(face.happy || 0, (feel === "excited" ? 0.95 : 0.7) * e);
      add("head", 0.03 * e, 0, Math.sin(t * 2.2) * 0.06 * e);
      lift += Math.abs(Math.sin(t * (feel === "excited" ? 6 : 3))) * (feel === "excited" ? 0.025 : 0.008) * e;
      if (feel === "excited") { add("leftUpperArm", 0, 0, -0.25 * e); add("rightUpperArm", 0, 0, 0.25 * e); }
    } else if (feel === "sad") {
      face.sad = 0.75 * e;
      add("head", -0.2 * e, 0, 0.06 * e);
      add("spine", -0.07 * e, 0, 0);
      add("chest", -0.05 * e, 0, 0);
    } else if (feel === "angry") {
      face.angry = 0.65 * e;
      add("head", -0.07 * e, Math.sin(t * 9) * 0.03 * e, 0);
      add("spine", -0.05 * e, 0, 0);
      add("rightUpperArm", -0.35 * sign * e, 0.45 * e, 0.55 * e);  // hands on hips
      add("rightLowerArm", 0, 1.9 * e, -1.35 * e);
      add("leftUpperArm", -0.35 * sign * e, -0.45 * e, -0.55 * e);
      add("leftLowerArm", 0, -1.9 * e, 1.35 * e);
    } else if (feel === "surprised") {
      face.surprised = 0.9 * e;
      add("spine", 0.08 * e, 0, 0);
      add("head", 0.06 * e, 0, 0);
      add("leftLowerArm", 0, -0.5 * e, 0.6 * e);
      add("rightLowerArm", 0, 0.5 * e, -0.6 * e);
    } else if (feel === "thinking") {
      face.relaxed = Math.max(face.relaxed || 0, 0.3 * e);
      add("head", 0.08 * e, 0.12 * e, -0.14 * e);
      gazeGoal.set(0.4, 0.3);
    } else if (feel === "playful") {
      face.happy = Math.max(face.happy || 0, 0.55 * e);
      if (input.felt < 0.6) face.blinkLeft = 1;  // a wink
      add("head", 0, 0.08 * e, 0.16 * e);
      add("hips", 0, 0, Math.sin(t * 3) * 0.04 * e);
    } else if (feel === "shy") {
      face.happy = Math.max(face.happy || 0, 0.35 * e);
      face.relaxed = Math.max(face.relaxed || 0, 0.35 * e);
      add("head", -0.12 * e, -0.2 * e, 0.12 * e);
      gazeGoal.set(-0.4, -0.2);
    }
  }

  // little moves of its own when nothing is happening
  if (st === "idle" && t > fidgetAt) {
    fidget = ["stretch", "tilt", "sway", "look", "hair"][Math.floor(Math.random() * 5)];
    fidgetStart = t;
    fidgetAt = t + 6 + Math.random() * 8;
  }
  const f = moveAmount(t - fidgetStart, 2.2);
  if (f && st === "idle") {
    if (fidget === "stretch") {
      add("spine", 0.08 * f, 0, 0);
      add("leftUpperArm", 0, 0, -0.3 * f);
      add("rightUpperArm", 0, 0, 0.3 * f);
      face.relaxed = Math.max(face.relaxed || 0, 0.6 * f);
    } else if (fidget === "tilt") add("head", 0, 0, 0.16 * f);
    else if (fidget === "sway") add("hips", 0, 0, 0.07 * f * Math.sin((t - fidgetStart) * 3));
    else if (fidget === "look") add("head", 0, 0.45 * f, 0);
    else {  // touches the hair
      add("leftUpperArm", 0.1, -0.3 * f, -1.0 * f);
      add("leftLowerArm", 0, -1.6 * f, 1.4 * f);
      add("head", 0, 0, -0.08 * f);
    }
  }

  // moves you ask for
  const m = input.move, s = input.since;
  const lengths = { wave: 2.2, dance: 4.0, cheer: 2.5, nod: 1.5 };
  const k = m ? moveAmount(s, lengths[m] || 0) : 0;
  if (k && vrm.generic && (m === "wave" || m === "cheer")) {
    add("head", 0.04 * k, Math.sin(s * 5) * 0.15 * k, 0.15 * k);
    add("spine", 0, Math.sin(s * 5) * 0.1 * k, Math.sin(s * 5) * 0.05 * k);
    if (m === "cheer") lift += Math.abs(Math.sin(s * 7)) * 0.05 * k;
    face.happy = k;
  } else if (k && m === "wave") {
    add("rightUpperArm", 0, 0, (ARM_DOWN - 1.3) * k);
    add("rightLowerArm", 0, 0, (2.6 + Math.sin(s * 11) * 0.28) * k);
    add("head", 0, -0.1 * k, 0.1 * k);
    face.happy = 0.85 * k;
  } else if (k && m === "nod") {
    add("head", -Math.abs(Math.sin(s * 8)) * 0.28 * k, 0, 0);
    face.happy = 0.5 * k;
  } else if (k && m === "cheer") {
    add("rightUpperArm", 0, 0, (ARM_DOWN - 1.3) * k);
    add("rightLowerArm", 0, 0, 2.75 * k);
    add("leftUpperArm", 0, 0, -(ARM_DOWN - 1.3) * k);
    add("leftLowerArm", 0, 0, -2.75 * k);
    lift += Math.abs(Math.sin(s * 7)) * 0.05 * k;
    face.happy = k;
  } else if (k && m === "dance") {
    const beat = s * 6.5;
    add("hips", 0, Math.sin(beat / 2) * 0.25 * k, Math.sin(beat) * 0.12 * k);
    add("spine", 0, -Math.sin(beat / 2) * 0.15 * k, -Math.sin(beat) * 0.08 * k);
    add("head", 0, 0, Math.sin(beat) * 0.12 * k);
    add("leftUpperArm", 0, Math.sin(beat) * 0.5 * k, -0.35 * k);
    add("rightUpperArm", 0, Math.sin(beat) * 0.5 * k, 0.35 * k);
    add("leftLowerArm", 0, -1.1 * k, 0.4 * k);
    add("rightLowerArm", 0, 1.1 * k, -0.4 * k);
    lift += Math.abs(Math.sin(beat)) * 0.035 * k;
    face.happy = 0.8 * k;
  }

  // a happy hop and wave when you call its name
  const c = moveAmount(input.called, 1.8);
  if (c) {
    lift += Math.max(0, Math.sin(input.called * 9)) * 0.03 * c * (input.called < 0.7);
    face.happy = Math.max(face.happy || 0, 0.9 * c);
    if (!(k && m)) {
      add("rightUpperArm", 0, 0, (ARM_DOWN - 1.3) * c);
      add("rightLowerArm", 0, 0, (2.6 + Math.sin(input.called * 12) * 0.25) * c);
    }
  }

  // blinking, never while smiling widely
  if (t > blinkAt) { blinkUntil = t + 0.13; blinkAt = t + 2 + Math.random() * 3.5; }
  face.blink = t < blinkUntil && !(face.happy > 0.6) ? 1 : st === "muted" ? 0.35 : 0;

  // put it on the model, smoothly
  // two easing stages: moves start and stop softly, like a real body (no snapping)
  const smooth = 1 - Math.exp(-dt * 11);
  for (const b in rest) {
    let [x, y, z] = pose[b] || [0, 0, 0];
    if (b === "leftUpperArm") z -= armRest;  // a model made in A-pose, not T-pose
    if (b === "rightUpperArm") z += armRest;
    euler.set(x * sign, y, z * sign);
    goal.setFromEuler(euler);
    rest[b].mid.slerp(goal, smooth);
    rest[b].now.slerp(rest[b].mid, smooth);
    rest[b].node.quaternion.copy(rest[b].now);
  }
  hopMid += (lift - hopMid) * Math.min(1, dt * 16);
  hop += (hopMid - hop) * Math.min(1, dt * 16);
  rest.hips.node.position.set(hipsRest.x + Math.sin(t * 0.5) * 0.012, hipsRest.y + hop - breath * 0.003, hipsRest.z);
  const em = vrm.expressionManager;
  for (const name of ["aa", "ih", "ou", "ee", "oh", "blink", "blinkLeft", "happy", "relaxed",
                      "surprised", "sad", "angry"]) {
    const now = em.getValue(name) || 0, want = face[name] || 0;
    em.setValue(name, name.startsWith("blink") ? want : now + (want - now) * Math.min(1, dt * 10));
  }
  vrm.update(dt);
}

let last = performance.now();
function loop(now) {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  input.since += dt;
  input.called += dt;
  input.felt += dt;
  if (vrm) animate(dt);
  renderer.render(scene, camera);
  if (!window.manual) requestAnimationFrame(loop);
}
requestAnimationFrame(loop);

// for tests: advance a set time and return a picture
window.step = (seconds) => {
  window.manual = true;
  for (let i = 0; i < Math.round(seconds * 60); i++) {
    input.since += 1 / 60; input.called += 1 / 60; input.felt += 1 / 60;
    if (vrm) animate(1 / 60);
  }
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL("image/png");
};
