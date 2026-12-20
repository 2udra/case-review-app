// The 3D viewer on the case review page.
// It uses three.js, which is saved in static/vendor/three, so no internet is needed.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { OBJLoader } from "three/addons/loaders/OBJLoader.js";

// ---- 1. The bones ----------------------------------------------------------
// One entry per bone file in static/models/hip.
const BONES = [
  { name: "Right hip bone", file: "right_hip_bone.obj" },
  { name: "Left hip bone", file: "left_hip_bone.obj" },
  { name: "Sacrum", file: "sacrum.obj" },
  { name: "Right femur", file: "right_femur.obj" },
  { name: "Left femur", file: "left_femur.obj" },
];

const container = document.getElementById("viewer");

// ---- 2. Scene, camera, renderer and lights ---------------------------------
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x18222d);

// In this model the numbers are millimetres and z points up.
const camera = new THREE.PerspectiveCamera(40, 1, 1, 5000);
camera.up.set(0, 0, 1);
scene.add(camera);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(window.devicePixelRatio);
container.append(renderer.domElement);

// Soft light from all around, plus one light that travels with the camera,
// so the side you are looking at is always lit.
scene.add(new THREE.HemisphereLight(0xffffff, 0x9aa5b1, 1.2));
const headlight = new THREE.DirectionalLight(0xffffff, 2);
headlight.position.set(200, 300, 0);
camera.add(headlight);

// Keep the picture the same size as its box on the page.
function resize() {
  camera.aspect = container.clientWidth / container.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(container.clientWidth, container.clientHeight);
}
window.addEventListener("resize", resize);
resize();

// ---- 3. Load the bones ------------------------------------------------------
const loader = new OBJLoader();
for (const bone of BONES) {
  bone.material = new THREE.MeshStandardMaterial({
    color: 0xe9dfc8,
    roughness: 0.8,
    transparent: true, // lets the opacity slider make the bone see-through
  });
  bone.object = await loader.loadAsync(container.dataset.modelUrl + bone.file);
  bone.object.traverse((child) => {
    if (child.isMesh) child.material = bone.material;
  });
  scene.add(bone.object);
}

// The middle of the model and a good viewing distance, used to aim the camera.
const box = new THREE.Box3();
for (const bone of BONES) box.expandByObject(bone.object);
const center = box.getCenter(new THREE.Vector3());
const distance = box.getSize(new THREE.Vector3()).length() * 1.3;
headlight.target.position.copy(center);
scene.add(headlight.target);

// ---- 4. Camera controls and view buttons -----------------------------------
// OrbitControls gives rotate (left-drag), zoom (scroll) and pan (right-drag).
const controls = new OrbitControls(camera, renderer.domElement);

// Where the camera stands for each view button. x is the patient's left,
// y is their back and z is up, so a camera at -y sees the patient from the front.
const VIEWS = {
  reset: [0.5, -1, 0.3],
  front: [0, -1, 0],
  side: [-1, 0, 0],
  back: [0, 1, 0],
};

function setView(name) {
  const direction = new THREE.Vector3(...VIEWS[name]).normalize();
  camera.position.copy(center).addScaledVector(direction, distance);
  controls.target.copy(center);
  controls.update();
}

for (const button of document.querySelectorAll("[data-view]")) {
  button.addEventListener("click", () => setView(button.dataset.view));
}
setView("reset");

// ---- 5. Show or hide each bone, and the opacity slider --------------------
const boneList = document.getElementById("bone-list");
for (const bone of BONES) {
  const tickBox = document.createElement("input");
  tickBox.type = "checkbox";
  tickBox.checked = true;
  tickBox.addEventListener("change", () => {
    bone.object.visible = tickBox.checked;
  });
  const label = document.createElement("label");
  label.append(tickBox, " " + bone.name);
  boneList.append(label);
}

document.getElementById("opacity").addEventListener("input", (event) => {
  const opacity = Number(event.target.value);
  for (const bone of BONES) {
    bone.material.opacity = opacity;
    // A see-through bone must not hide what is behind it.
    bone.material.depthWrite = opacity === 1;
  }
});

// ---- 6. Measure a distance -------------------------------------------------
// Each measurement is a pair of points: [[x, y, z], [x, y, z]], in millimetres.
// The list starts with the measurements already saved for this case.
let measurements = JSON.parse(document.getElementById("saved-measurements").textContent);
let measuring = false;
let firstPoint = null; // the first click of a measurement that is not finished yet

// The red dots and lines. They are drawn last and ignore depth,
// so they stay visible even when they are behind a bone.
const drawings = new THREE.Group();
drawings.renderOrder = 1;
scene.add(drawings);
const red = { color: 0xff3b30, depthTest: false, transparent: true };
const dotShape = new THREE.SphereGeometry(3);
const dotMaterial = new THREE.MeshBasicMaterial(red);
const lineMaterial = new THREE.LineBasicMaterial(red);

function dot(point) {
  const mesh = new THREE.Mesh(dotShape, dotMaterial);
  mesh.position.set(...point);
  return mesh;
}

// Redraw everything from the measurements list: the 3D drawings and the list on the page.
const measurementList = document.getElementById("measurement-list");
function drawMeasurements() {
  drawings.clear();
  measurementList.replaceChildren();
  if (firstPoint) drawings.add(dot(firstPoint));

  measurements.forEach(([a, b], index) => {
    const start = new THREE.Vector3(...a);
    const end = new THREE.Vector3(...b);
    const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([start, end]), lineMaterial);
    drawings.add(dot(a), dot(b), line);

    const item = document.createElement("li");
    item.textContent = `${start.distanceTo(end).toFixed(1)} mm `;
    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.textContent = "Delete";
    deleteButton.addEventListener("click", () => {
      measurements.splice(index, 1);
      drawMeasurements();
      saveMeasurements();
    });
    item.append(deleteButton);
    measurementList.append(item);
  });
}

// Send the whole list to the server, so it is still there after a refresh or a new login.
const saveStatus = document.getElementById("save-status");
async function saveMeasurements() {
  const response = await fetch(container.dataset.saveUrl, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]").value,
    },
    body: JSON.stringify(measurements),
  });
  saveStatus.textContent = response.ok ? "Measurements saved." : "Could not save the measurements.";
}

// Find the point on a visible bone under the mouse, or null if the click missed.
const raycaster = new THREE.Raycaster();
function pointOnBone(event) {
  const area = renderer.domElement.getBoundingClientRect();
  const mouse = new THREE.Vector2(
    ((event.clientX - area.left) / area.width) * 2 - 1,
    -((event.clientY - area.top) / area.height) * 2 + 1,
  );
  raycaster.setFromCamera(mouse, camera);
  const visibleBones = BONES.filter((bone) => bone.object.visible).map((bone) => bone.object);
  const hits = raycaster.intersectObjects(visibleBones);
  if (hits.length === 0) return null;
  return hits[0].point.toArray().map((number) => Math.round(number * 10) / 10);
}

const measureButton = document.getElementById("measure-button");
measureButton.addEventListener("click", () => {
  measuring = !measuring;
  firstPoint = null;
  measureButton.textContent = measuring ? "Stop measuring" : "Measure a distance";
  container.classList.toggle("measuring", measuring);
  drawMeasurements();
});

// A click adds a point. A drag is the camera moving, so it is ignored.
let pressedAt = null;
renderer.domElement.addEventListener("pointerdown", (event) => {
  pressedAt = [event.clientX, event.clientY];
});
renderer.domElement.addEventListener("pointerup", (event) => {
  if (!measuring || !pressedAt) return;
  const moved = Math.hypot(event.clientX - pressedAt[0], event.clientY - pressedAt[1]);
  if (moved > 5) return;
  const point = pointOnBone(event);
  if (!point) return;

  if (firstPoint) {
    measurements.push([firstPoint, point]);
    firstPoint = null;
    saveMeasurements();
  } else {
    firstPoint = point;
  }
  drawMeasurements();
});

drawMeasurements(); // show the saved measurements when the page opens

// ---- Draw the picture, again and again --------------------------------------
renderer.setAnimationLoop(() => renderer.render(scene, camera));
