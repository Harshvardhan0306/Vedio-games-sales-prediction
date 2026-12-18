import { THREE, clearGroup, createScene, getThemeColors, setFallback } from "./three-utils.js";



function addLights(scene) {
  scene.add(new THREE.HemisphereLight(0xb8efff, 0x09131f, 2.0));
  const key = new THREE.DirectionalLight(0xffffff, 2.1);
  key.position.set(6, 9, 7);
  scene.add(key);
  const teal = new THREE.PointLight(0x3dd6c6, 22, 24);
  teal.position.set(-5, 3, 2);
  scene.add(teal);
  const violet = new THREE.PointLight(0xad91ff, 16, 20);
  violet.position.set(4, 2, -4);
  scene.add(violet);
}

function makeMaterial(color, emissive = color, intensity = 0.12) {
  return new THREE.MeshStandardMaterial({
    color,
    roughness: 0.32,
    metalness: 0.3,
    emissive,
    emissiveIntensity: intensity,
  });
}

function initController() {
  const container = document.getElementById("controller-scene");
  if (!container) return;
  const runtime = createScene(container, { cameraPosition: [0, 4.4, 5.3], enablePan: false });
  if (!runtime) {
    setFallback(container, "🎮");
    return;
  }

  const { scene, camera, controls, colors } = runtime;
  addLights(scene);
  const rimTeal = new THREE.DirectionalLight(0x3dd6c6, 2.2);
  rimTeal.position.set(-6, 4, -5);
  scene.add(rimTeal);
  const rimViolet = new THREE.DirectionalLight(0xad91ff, 2.0);
  rimViolet.position.set(6, 3, -5);
  scene.add(rimViolet);
  controls.enabled = false;

  const controller = new THREE.Group();
  controller.scale.setScalar(1.22);
  scene.add(controller);
  const shell = makeMaterial("#183754", "#12898d", 0.28);
  const grip = makeMaterial("#0e1f33", "#1e3d66", 0.36);
  const stickMaterial = makeMaterial("#b7cbe0", colors.cyan, 0.55);
  const body = new THREE.Mesh(new THREE.SphereGeometry(1, 40, 28), shell);
  body.scale.set(2.15, 0.42, 1.15);
  controller.add(body);
  const accentRing = new THREE.Mesh(
    new THREE.TorusGeometry(1.05, 0.035, 16, 48),
    makeMaterial("#3dd6c6", "#ad91ff", 0.85)
  );
  accentRing.rotation.x = Math.PI / 2;
  accentRing.scale.set(1.9, 1.05, 1);
  controller.add(accentRing);
  for (const side of [-1, 1]) {
    const handle = new THREE.Mesh(new THREE.SphereGeometry(0.7, 28, 20), grip);
    handle.position.set(side * 1.5, -0.22, 0.18);
    handle.scale.set(0.78, 0.62, 1.46);
    handle.position.z = 0.52;
    handle.rotation.y = side * 0.28;
    controller.add(handle);
    const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.22, 0.48, 24), stickMaterial);
    stick.position.set(side < 0 ? -0.72 : 0.8, 0.32, 0.57);
    controller.add(stick);
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.1, 28), grip);
    cap.position.copy(stick.position);
    cap.position.y += 0.26;
    controller.add(cap);
  }
  const dpadMaterial = makeMaterial("#a9c2d9", colors.blue, 0.38);
  const dpad = new THREE.Group();
  const horizontal = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.13, 0.24), dpadMaterial);
  const vertical = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.13, 0.82), dpadMaterial);
  dpad.add(horizontal, vertical);
  dpad.position.set(-1.25, 0.31, 0.03);
  controller.add(dpad);
  const buttonColors = ["#45d6bd", "#5aaeff", "#b18cff", "#ff7286"];
  const buttonPositions = [[1.25, 0.35, -0.28], [1.55, 0.35, 0.02], [0.95, 0.35, 0.02], [1.25, 0.35, 0.32]];
  buttonPositions.forEach((position, index) => {
    const material = makeMaterial(buttonColors[index], buttonColors[index], 0.65);
    const button = new THREE.Mesh(new THREE.SphereGeometry(0.17, 24, 16), material);
    button.position.set(...position);
    button.scale.y = 0.7;
    controller.add(button);
  });
  const reflection = new THREE.Mesh(
    new THREE.RingGeometry(1.4, 2.75, 48),
    new THREE.MeshBasicMaterial({ color: 0x3dd6c6, transparent: true, opacity: 0.18, side: THREE.DoubleSide })
  );
  reflection.rotation.x = -Math.PI / 2;
  reflection.position.y = -1.12;
  reflection.scale.set(1.35, 0.6, 1);
  scene.add(reflection);
  const shadow = new THREE.Mesh(
    new THREE.CircleGeometry(2.5, 48),
    new THREE.MeshBasicMaterial({ color: 0x06121e, transparent: true, opacity: 0.48 })
  );
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = -1.14;
  shadow.scale.set(1.35, 0.56, 1);
  scene.add(shadow);

  const particleCount = window.innerWidth < 700 ? 34 : 82;
  const positions = new Float32Array(particleCount * 3);
  for (let index = 0; index < particleCount; index += 1) {
    positions[index * 3] = (Math.random() - 0.5) * 10;
    positions[index * 3 + 1] = (Math.random() - 0.5) * 6;
    positions[index * 3 + 2] = (Math.random() - 0.5) * 8;
  }
  const particleGeometry = new THREE.BufferGeometry();
  particleGeometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  const particles = new THREE.Points(
    particleGeometry,
    new THREE.PointsMaterial({ color: colors.cyan, size: 0.045, transparent: true, opacity: 0.72 })
  );
  scene.add(particles);

  const target = { x: 0.08, y: -0.12 };
  let dragging = false;
  let previous = { x: 0, y: 0 };
  container.addEventListener("pointermove", (event) => {
    const bounds = container.getBoundingClientRect();
    if (dragging) {
      target.y += (event.clientX - previous.x) * 0.009;
      target.x += (event.clientY - previous.y) * 0.007;
      previous = { x: event.clientX, y: event.clientY };
    } else {
      target.y = ((event.clientX - bounds.left) / bounds.width - 0.5) * 0.45;
      target.x = ((event.clientY - bounds.top) / bounds.height - 0.5) * 0.25;
    }
  });
  container.addEventListener("pointerdown", (event) => {
    dragging = true;
    previous = { x: event.clientX, y: event.clientY };
    container.setPointerCapture?.(event.pointerId);
  });
  container.addEventListener("pointerup", () => { dragging = false; });
  runtime.controls.enabled = false;
  runtime.onFrame = () => {
    if (!dragging && !matchMedia("(prefers-reduced-motion: reduce)").matches) target.y = Math.sin(performance.now()/3200)*0.32;
    controller.rotation.x += (target.x - controller.rotation.x) * 0.045;
    controller.rotation.y += (target.y - controller.rotation.y) * 0.045;
    particles.rotation.y += 0.0007;
  };
  camera.lookAt(0, 0, 0);
  runtime.render();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initController, { once: true });
} else {
  initController();
}
