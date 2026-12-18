import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js";
import { OrbitControls } from "https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/controls/OrbitControls.js";

const activeScenes = new Set();
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

export function getThemeColors() {
  const styles = getComputedStyle(document.documentElement);
  return {
    cyan: styles.getPropertyValue("--cyan").trim() || "#3dd6c6",
    blue: styles.getPropertyValue("--blue").trim() || "#55a9ff",
    violet: styles.getPropertyValue("--violet").trim() || "#ad91ff",
    text: styles.getPropertyValue("--text").trim() || "#edf5fb",
    muted: styles.getPropertyValue("--muted").trim() || "#8299ab",
    grid: styles.getPropertyValue("--border").trim() || "rgba(148,181,207,.16)",
  };
}

export function setFallback(container, message = "3D preview unavailable") {
  container.querySelector("canvas")?.remove();
  let fallback = container.querySelector(".three-fallback");
  if (!fallback) {
    fallback = document.createElement("div");
    fallback.className = "three-fallback";
    container.appendChild(fallback);
  }
  fallback.textContent = message;
  return fallback;
}

export function createScene(container, options = {}) {
  if (!container) return null;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
  } catch (error) {
    setFallback(container);
    return null;
  }

  const scene = new THREE.Scene();
  const rect = container.getBoundingClientRect();
  const width = Math.max(1, rect.width);
  const height = Math.max(1, rect.height);
  const camera = options.orthographic
    ? new THREE.OrthographicCamera(-width/2, width/2, height/2, -height/2, 1, 8000)
    : new THREE.PerspectiveCamera(38, width / height, 0.1, 1000);
  camera.position.set(...(options.cameraPosition || [8, 7, 10]));
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.25));
  renderer.setSize(width, height);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.setClearColor(0x000000, 0);
  container.querySelector(".three-fallback")?.remove();
  container.appendChild(renderer.domElement);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.enablePan = options.enablePan ?? true;
  controls.autoRotate = options.autoRotate ?? false;
  controls.autoRotateSpeed = 0.7;
  controls.addEventListener("change", () => {
    if (reducedMotion.matches) renderer.render(scene,camera);
  });

  let visible = true;
  let disposed = false;
  let frameId = 0;
  let runtime;
  const colors = getThemeColors();
  const render = () => {
    if (disposed || document.hidden || !visible) return;
    controls.update();
    runtime?.onFrame?.(scene, camera, renderer);
    renderer.render(scene, camera);
  };
  let lastFrame = -Infinity;
  const animate = (now=performance.now()) => {
    if (disposed || document.hidden || !visible) {
      frameId = 0;
      return;
    }
    if (now - lastFrame >= 33) {
      lastFrame = now;
      if (runtime?.onFrame || controls.autoRotate) render();
      else if (controls.update()) renderer.render(scene,camera);
    }
    if (!reducedMotion.matches) frameId = requestAnimationFrame(animate);
  };
  const scheduleResume = () => {
    cancelAnimationFrame(frameId);
    frameId = 0;
    if (disposed || document.hidden || !visible) return;
    if (reducedMotion.matches) render();
    else { render(); animate(); }
  };
  const resize = () => {
    const bounds = container.getBoundingClientRect();
    const nextWidth = Math.max(1, bounds.width);
    const nextHeight = Math.max(1, bounds.height);
    if (camera.isOrthographicCamera) {
      camera.left = -nextWidth/2;
      camera.right = nextWidth/2;
      camera.top = nextHeight/2;
      camera.bottom = -nextHeight/2;
    } else camera.aspect = nextWidth / nextHeight;
    camera.updateProjectionMatrix();
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.25));
    renderer.setSize(nextWidth, heightForBounds(nextHeight));
    render();
  };
  function heightForBounds(nextHeight) {
    return nextHeight;
  }

  const resizeObserver = new ResizeObserver(resize);
  resizeObserver.observe(container);
  const intersectionObserver = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible) scheduleResume();
    else {
      cancelAnimationFrame(frameId);
      frameId = 0;
    }
  });
  intersectionObserver.observe(container);
  const visibilityChange = () => {
    if (document.hidden) {
      cancelAnimationFrame(frameId);
      frameId = 0;
    } else {
      scheduleResume();
    }
  };
  const motionChange = () => {
    scheduleResume();
  };
  document.addEventListener("visibilitychange", visibilityChange);
  reducedMotion.addEventListener("change", motionChange);

  runtime = {
    THREE,
    scene,
    camera,
    renderer,
    controls,
    colors,
    onFrame: options.onFrame || null,
    render,
    dispose() {
      if (disposed) return;
      disposed = true;
      cancelAnimationFrame(frameId);
      resizeObserver.disconnect();
      intersectionObserver.disconnect();
      document.removeEventListener("visibilitychange", visibilityChange);
      reducedMotion.removeEventListener("change", motionChange);
      controls.dispose();
      scene.traverse((object) => {
        object.geometry?.dispose();
        if (Array.isArray(object.material)) object.material.forEach((material) => material.dispose());
        else object.material?.dispose();
      });
      renderer.dispose();
      renderer.domElement.remove();
      activeScenes.delete(runtime);
    },
  };
  activeScenes.add(runtime);
  animate();
  return runtime;
}

window.addEventListener("pagehide", () => {
  activeScenes.forEach((runtime) => runtime.dispose());
});

export function clearGroup(group) {
  if (!group) return;
  group.traverse((object) => {
    object.geometry?.dispose();
    if (Array.isArray(object.material)) {
      object.material.forEach((material) => {
        material.map?.dispose?.();
        material.dispose();
      });
    } else if (object.material) {
      object.material.map?.dispose?.();
      object.material.dispose();
    }
  });
  group.clear();
}

export { THREE };