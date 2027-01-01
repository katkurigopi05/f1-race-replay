import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { repeatingDetailMaps } from "./surface-materials.js";

const MODEL_URL = "/static/models/cars.glb";
// Materials that take a colour of their own on each car
const TINTED = new Set(["paint", "trim", "accent", "drs", "helmet", "band", "brake"]);

function detail(surface, repeat, normalStrength) {
  const maps = repeatingDetailMaps(surface);
  for (const texture of [maps.normalMap, maps.roughnessMap]) texture.repeat.set(repeat, repeat);
  return { ...maps, normalScale: new THREE.Vector2(normalStrength, normalStrength) };
}

function makeMaterials(vertexColors) {
  const standard = (options) => new THREE.MeshStandardMaterial({ vertexColors, ...options });
  // Lacquered paint: a clear, mirror-like coat over a slightly metallic base
  const lacquer = (options) => new THREE.MeshPhysicalMaterial({
    vertexColors, metalness: 0.25, roughness: 0.36, clearcoat: 1, clearcoatRoughness: 0.05, ...options,
  });
  return {
    paint: lacquer({}),
    trim: lacquer({}),
    accent: lacquer({ metalness: 0 }),
    drs: lacquer({}),
    helmet: lacquer({ metalness: 0.1, roughness: 0.25 }),
    visor: lacquer({ color: 0x0c0f14, metalness: 0.6, roughness: 0.12 }),
    // The weave repeats every few millimetres; the model's UVs are in metres
    carbon: standard({ color: 0x17191d, metalness: 0.3, roughness: 0.55, ...detail("carbon", 48, 0.3) }),
    dark: standard({ color: 0x07080a, roughness: 0.8 }),
    rubber: standard({ color: 0x141518, roughness: 1, ...detail("rubber", 4, 0.35) }),
    rim: standard({ color: 0x7a818c, metalness: 0.92, roughness: 0.3 }),
    cover: standard({ color: 0x15171b, metalness: 0.45, roughness: 0.38 }),
    band: standard({ roughness: 0.7 }),
    brake: new THREE.MeshBasicMaterial(),
    glass: lacquer({ color: 0x0b0f15, metalness: 0.5, roughness: 0.08 }),
    lamp: lacquer({ color: 0xe8eef5, metalness: 0.1, roughness: 0.15 }),
    beacon: new THREE.MeshBasicMaterial({ color: 0xffa000 }),
  };
}

function armPart(material) {
  // One metre long along X, thin and wide like an aerofoil: the rig stretches it to length
  const arm = new THREE.CylinderGeometry(0.5, 0.5, 1, 8).rotateZ(Math.PI / 2).scale(1, 0.02, 0.05);
  return { anchor: "arm", tint: null, geometry: arm, material };
}

/** Plain shapes to show while the model loads, or if it cannot be loaded. */
export function placeholderCarParts() {
  const materials = makeMaterials(false);
  const body = new THREE.BoxGeometry(0.8, 0.45, 4.6).translate(0, 0.4, 0.1);
  const floor = new THREE.BoxGeometry(1.8, 0.08, 4.2).translate(0, 0.14, -0.4);
  const wheel = new THREE.CylinderGeometry(0.35, 0.35, 0.37, 20).rotateZ(Math.PI / 2);
  const coupe = new THREE.BoxGeometry(1.9, 0.6, 4.6).translate(0, 0.5, 0);
  return [
    { anchor: "chassis", tint: "paint", geometry: body, material: materials.paint },
    { anchor: "chassis", tint: null, geometry: floor, material: materials.carbon },
    { anchor: "wheelFront", tint: null, geometry: wheel, material: materials.rubber },
    { anchor: "wheelRear", tint: null, geometry: wheel, material: materials.rubber },
    { anchor: "safety", tint: "paint", geometry: coupe, material: materials.paint },
    armPart(materials.carbon),
  ];
}

/**
 * Loads the Blender-built cars. Object names are "<anchor>__<material>" (see tools/blender).
 * The safety car's parts have the anchors "safety" and "safetyWheel".
 */
export async function loadCarParts(url = MODEL_URL) {
  const { scene } = await new GLTFLoader().loadAsync(url);
  const materials = makeMaterials(true);
  const parts = [];
  scene.traverse((object) => {
    if (!object.isMesh) return;
    const [anchor, name] = object.name.split("__");
    if (!materials[name]) throw new Error(`Car model part "${object.name}" has no material`);
    parts.push({ anchor, tint: TINTED.has(name) ? name : null, geometry: object.geometry, material: materials[name] });
  });
  if (!parts.length) throw new Error(`No car parts found in ${url}`);
  const plainCarbon = materials.carbon.clone();
  plainCarbon.vertexColors = false;
  return [...parts, armPart(plainCarbon)];
}
