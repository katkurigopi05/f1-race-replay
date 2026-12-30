import * as THREE from "three";

const COLORS = { paint: 0xb9c0c8, trim: 0x121418, accent: 0xd0021b, brake: 0x5a0808 };
const WHEEL_X = 0.83;
const WHEEL_Y = 0.345;
const AXLES_Z = [1.42, -1.32];
const BEACON_HEIGHT = 1.6;
const BRIGHT = { color: 0xffb300, intensity: 28 };
const DIM = { color: 0xff5500, intensity: 6 };

/** The silver safety car with its flashing amber light bar. Its bodywork comes from the car model. */
export class SafetyCar {
  constructor() {
    this.group = new THREE.Group();
    this.group.visible = false;
    this.bodywork = new THREE.Group();
    this.group.add(this.bodywork);
    this.wheels = [];
    this.lights = null;
    this.beacon = new THREE.PointLight(0xffa000, 18, 35, 1.5);
    this.beacon.position.set(0, BEACON_HEIGHT, -0.15);
    this.group.add(this.beacon);
  }

  /** @param {Array} parts from loadCarParts(); parts of other cars are left out */
  setParts(parts) {
    this.bodywork.clear();
    this.wheels = AXLES_Z.flatMap((z) => [WHEEL_X, -WHEEL_X].map((x) => {
      const wheel = new THREE.Group();
      wheel.position.set(x, WHEEL_Y, z);
      // The wheel is modelled for the left side
      const face = new THREE.Group();
      face.rotation.y = x < 0 ? Math.PI : 0;
      wheel.add(face);
      this.bodywork.add(wheel);
      return { wheel, face };
    }));
    for (const part of parts) {
      if (part.anchor === "safety") this.bodywork.add(this._mesh(part));
      if (part.anchor === "safetyWheel") for (const { face } of this.wheels) face.add(this._mesh(part));
    }
  }

  _mesh(part) {
    const isTinted = part.tint in COLORS;
    const material = isTinted ? part.material.clone() : part.material;
    if (isTinted) material.color.setHex(COLORS[part.tint]);
    if (material.isMeshBasicMaterial && !part.tint) this.lights = material;
    const mesh = new THREE.Mesh(part.geometry, material);
    mesh.castShadow = mesh.receiveShadow = true;
    return mesh;
  }

  /** @param {number} radians how far the wheels turned since the last frame */
  roll(radians) {
    for (const { wheel } of this.wheels) wheel.rotation.x = (wheel.rotation.x + radians) % (Math.PI * 2);
  }

  flash(isBright) {
    const { color, intensity } = isBright ? BRIGHT : DIM;
    this.lights?.color.setHex(color);
    this.beacon.intensity = intensity;
  }
}
