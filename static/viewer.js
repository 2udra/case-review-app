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
  document.getElementById("opacity-value").textContent = `${Math.round(opacity * 100)}%`;
  for (const bone of BONES) {
    bone.material.opacity = opacity;
    // A see-through bone must not hide what is behind it.
    bone.material.depthWrite = opacity === 1;
  }
});

// ---- 6. Measure a distance -------------------------------------------------
// Each measurement has a number and two points, in millimetres:
// { number: 1, points: [[x, y, z], [x, y, z]] }. The server chooses the number.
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
// A second colour, for the measurement whose row in the list the mouse is over.
const highlightColor = 0x00d5ff;
const dotHighlight = new THREE.MeshBasicMaterial({ ...red, color: highlightColor });
const lineHighlight = new THREE.LineBasicMaterial({ ...red, color: highlightColor });

function dot(point) {
  const mesh = new THREE.Mesh(dotShape, dotMaterial);
  mesh.position.set(...point);
  return mesh;
}

// The small number shown on each line. three.js cannot draw text, so the number
// is painted on a small canvas and shown as a sprite, which always faces the camera.
// The picture for each number is made once and then reused.
const labelMaterials = new Map();
function labelMaterial(number) {
  if (!labelMaterials.has(number)) {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 64;
    const pen = canvas.getContext("2d");
    pen.font = "bold 44px sans-serif";
    pen.textAlign = "center";
    pen.textBaseline = "middle";
    // White with a dark outline, so the number reads on a bone and on the background.
    pen.lineWidth = 8;
    pen.strokeStyle = "#18222d";
    pen.strokeText(number, 32, 35);
    pen.fillStyle = "white";
    pen.fillText(number, 32, 35);
    const picture = new THREE.CanvasTexture(canvas);
    picture.colorSpace = THREE.SRGBColorSpace;
    // sizeAttenuation false: the label keeps the same size on screen at any zoom.
    labelMaterials.set(number, new THREE.SpriteMaterial({ map: picture, depthTest: false, sizeAttenuation: false }));
  }
  return labelMaterials.get(number);
}

// Redraw everything from the measurements list: the 3D drawings and the list on the page.
const measurementList = document.getElementById("measurement-list");
function drawMeasurements() {
  drawings.clear();
  measurementList.replaceChildren();
  if (firstPoint) drawings.add(dot(firstPoint));

  // The same number is shown on the line, in the list and in the history.
  for (const { number, points: [a, b] } of measurements) {
    const start = new THREE.Vector3(...a);
    const end = new THREE.Vector3(...b);
    const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([start, end]), lineMaterial);
    const label = new THREE.Sprite(labelMaterial(number));
    label.position.lerpVectors(start, end, 0.5); // exactly in the middle of the line
    label.scale.set(0.03, 0.03, 1);
    label.renderOrder = 1; // drawn after the line, so the line does not cross the number
    const dots = [dot(a), dot(b)];
    drawings.add(...dots, line, label);

    const item = document.createElement("li");
    item.textContent = `${number}: ${start.distanceTo(end).toFixed(1)} mm `;
    // Pointing at a row in the list highlights its line in the 3D view.
    const setHighlight = (on) => {
      line.material = on ? lineHighlight : lineMaterial;
      label.material.color.set(on ? highlightColor : 0xffffff);
      for (const point of dots) {
        point.material = on ? dotHighlight : dotMaterial;
        point.scale.setScalar(on ? 2 : 1);
      }
    };
    item.addEventListener("mouseenter", () => setHighlight(true));
    item.addEventListener("mouseleave", () => setHighlight(false));
    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.innerHTML = '<svg class="icon" width="18" height="18" aria-hidden="true"><use href="#icon-delete"></use></svg>';
    deleteButton.title = `Delete measurement ${number}`;
    deleteButton.addEventListener("click", () => deleteMeasurement(number));
    item.append(deleteButton);
    measurementList.append(item);
  }
}

// Every change goes to the server straight away, so it is still there after a refresh.
// The page only shows what the server accepted.
const saveStatus = document.getElementById("save-status");
async function send(url, data) {
  const response = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]").value,
    },
    body: JSON.stringify(data),
  });
  saveStatus.textContent = response.ok ? "Measurements saved." : "Could not save the measurements.";
  if (!response.ok) return null;
  refreshHistory();
  return response.json();
}

async function addMeasurement(points) {
  const answer = await send(container.dataset.saveUrl, points);
  if (!answer) return;
  measurements.push({ number: answer.number, points }); // the number the server chose
  drawMeasurements();
}

async function deleteMeasurement(number) {
  const answer = await send(`${container.dataset.saveUrl}${number}/delete/`, null);
  if (!answer) return;
  measurements = measurements.filter((measurement) => measurement.number !== number);
  drawMeasurements();
}

// The History table is built by the server. After a save, fetch this page again
// and swap in its fresh History section, so the new row shows without a reload.
async function refreshHistory() {
  const response = await fetch(location.href);
  const freshPage = new DOMParser().parseFromString(await response.text(), "text/html");
  document.getElementById("history").replaceWith(freshPage.getElementById("history"));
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
  // A click must not land on the part of a bone that the cut has hidden.
  const hits = raycaster.intersectObjects(visibleBones)
    .filter((hit) => !cutDirection.value || cutPlane.distanceToPoint(hit.point) >= 0);
  if (hits.length === 0) return null;
  return hits[0].point.toArray().map((number) => Math.round(number * 10) / 10);
}

const measureButton = document.getElementById("measure-button");
measureButton.addEventListener("click", () => {
  measuring = !measuring;
  firstPoint = null;
  measureButton.querySelector("span").textContent = measuring ? "Stop measuring" : "Measure a distance";
  measureButton.classList.toggle("on", measuring);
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
  // A second click on the very same spot (a double-click) would measure 0.0 mm, so ignore it.
  if (firstPoint && point.every((value, i) => value === firstPoint[i])) return;

  if (firstPoint) {
    addMeasurement([firstPoint, point]); // the second click finishes the measurement
    firstPoint = null;
  } else {
    firstPoint = point;
  }
  drawMeasurements();
});

drawMeasurements(); // show the saved measurements when the page opens

// ---- 7. Cut through the bones ----------------------------------------------
// A three.js clipping plane hides everything behind it. Only the bones are cut,
// so measurements stay visible. The cut is only a view: it is not saved.
// Each direction points at the side that is kept.
const CUTS = { front: [0, 1, 0], side: [-1, 0, 0], top: [0, 0, -1] };
const cutPlane = new THREE.Plane();
const cutDirection = document.getElementById("cut-direction");
const cutPosition = document.getElementById("cut-position");
renderer.localClippingEnabled = true;

function updateCut() {
  const cut = CUTS[cutDirection.value]; // undefined for "No cut"
  cutPosition.disabled = !cut;
  if (cut) {
    const point = box.min.clone().lerp(box.max, Number(cutPosition.value));
    cutPlane.setFromNormalAndCoplanarPoint(new THREE.Vector3(...cut), point);
  }
  for (const bone of BONES) {
    bone.material.clippingPlanes = cut ? [cutPlane] : null;
    bone.material.side = cut ? THREE.DoubleSide : THREE.FrontSide; // show the inside of a cut bone
    bone.material.needsUpdate = true;
  }
}
cutDirection.addEventListener("change", updateCut);
cutPosition.addEventListener("input", updateCut);
updateCut();

// ---- Draw the picture, again and again --------------------------------------
renderer.setAnimationLoop(() => renderer.render(scene, camera));
