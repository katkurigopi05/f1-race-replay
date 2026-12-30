import * as THREE from "three";
import { WHEEL_CORNERS } from "./suspension-physics.js";

const DRS_PIVOT = [0, 0.832, -2.345];
export const DRS_CLOSED_RAD = 0.52;
export const DRS_OPEN_RAD = 0.06;

// Suspension arms of the left wheels, from the chassis to the wheel, in metres from the wheel's
// centre: [chassis x, y, z, wheel x, y, z]. x is measured from the middle of the car.
const FRONT_ARMS = [
  [0.13, 0.14, 0.24, 0.715, 0.135, 0.01], // upper wishbone
  [0.17, 0.17, -0.3, 0.715, 0.135, -0.01],
  [0.12, -0.05, 0.22, 0.73, -0.125, 0.01], // lower wishbone
  [0.17, -0.02, -0.34, 0.73, -0.125, -0.01],
  [0.16, 0.15, -0.05, 0.7, -0.1, 0], // pushrod
  [0.13, 0.05, 0.12, 0.72, 0.045, 0.11], // track rod
];
const REAR_ARMS = [
  [0.1, 0.11, 0.26, 0.61, 0.135, 0.01], // upper wishbone
  [0.07, 0.13, -0.2, 0.61, 0.135, -0.01],
  [0.12, -0.12, 0.28, 0.62, -0.13, 0.01], // lower wishbone
  [0.08, -0.1, -0.22, 0.62, -0.13, -0.01],
  [0.12, 0.02, 0.1, 0.6, 0.11, 0.02], // pullrod
  [0.06, 0, 0, 0.62, 0, 0], // driveshaft
];

const CLOSE_UP_CAMERAS = new Set(["chase", "onboard"]);
const CLOSE_UP_SHARE = 0.2;

/** Cameras right next to the car they follow. */
export const isCloseUpCamera = (mode) => CLOSE_UP_CAMERAS.has(mode);

/**
 * How large to draw the cars. The setting enlarges them so they can be seen from far away; next to
 * a car that would make them overlap, so close cameras use only a small part of it.
 */
export function carSizeFor(cameraMode, setting) {
  return isCloseUpCamera(cameraMode) ? 1 + (setting - 1) * CLOSE_UP_SHARE : setting;
}

const UNIT_X = new THREE.Vector3(1, 0, 0);
const armDirection = new THREE.Vector3();

function child(parent, x = 0, y = 0, z = 0) {
  const node = new THREE.Object3D();
  node.position.set(x, y, z);
  parent.add(node);
  return node;
}

function makeSelectionRing() {
  const geometry = new THREE.RingGeometry(3.05, 3.22, 64);
  geometry.rotateX(-Math.PI / 2);
  const ring = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({
    color: 0x00e5ff, side: THREE.DoubleSide, transparent: true, opacity: 0.85,
  }));
  ring.position.y = 0.05;
  ring.visible = false;
  return ring;
}

function makeCorner(group, corner) {
  const upright = child(group, corner.x, corner.y, corner.z);
  const steer = child(upright);
  const spin = child(steer);
  // The wheel and brake duct are modelled for the left side; turn them round on the right
  const turned = corner.side < 0 ? Math.PI : 0;
  const face = child(spin);
  const duct = child(steer);
  face.rotation.y = duct.rotation.y = turned;
  const arms = (corner.isFront ? FRONT_ARMS : REAR_ARMS).map((ends) => ({ node: child(group), ends }));
  return { corner, upright, steer, spin, face, duct, arms };
}

/**
 * The moving skeleton of one car: nodes only, no bodywork. CarFleet draws the bodywork of every
 * car at these nodes. Nose along +Z, roof along +Y, 5.4 m by 2 m.
 * @param {{paint, trim, accent, helmet}} livery from liveryFor()
 */
export function makeCarRig(livery, contactShadow) {
  const group = new THREE.Group();
  const chassisGroup = child(group);
  const drsFlap = child(chassisGroup, ...DRS_PIVOT);
  drsFlap.rotation.x = DRS_CLOSED_RAD;
  const corners = WHEEL_CORNERS.map((corner) => makeCorner(group, corner));
  const front = corners.filter((c) => c.corner.isFront);
  const rear = corners.filter((c) => !c.corner.isFront);

  const selRing = makeSelectionRing();
  group.add(selRing);
  if (contactShadow) group.add(contactShadow);

  const paint = new THREE.Color(livery.paint);
  group.userData = {
    chassisGroup,
    drsFlap,
    corners,
    wheels: corners.map((c) => c.spin),
    wheelUprights: corners.map((c) => c.upright),
    steerGroups: corners.map((c) => c.steer),
    contactShadow: contactShadow || null,
    selRing,
    currentTyre: -1,
    // Where each kind of part is drawn, and the colours that differ between cars
    anchors: {
      chassis: [chassisGroup],
      drs: [drsFlap],
      wheelFront: front.map((c) => c.face),
      wheelRear: rear.map((c) => c.face),
      ductFront: front.map((c) => c.duct),
      arm: corners.flatMap((c) => c.arms.map((arm) => arm.node)),
    },
    colors: {
      paint,
      trim: new THREE.Color(livery.trim),
      accent: new THREE.Color(livery.accent),
      drs: paint.clone(),
      helmet: new THREE.Color(livery.helmet),
      band: new THREE.Color(0xcccccc),
      brake: new THREE.Color(0x2a0505),
    },
  };
  return group;
}

/** Stretches an arm, one metre long along X, between two points. */
function placeArm(node, ix, iy, iz, ox, oy, oz) {
  armDirection.set(ox - ix, oy - iy, oz - iz);
  const length = armDirection.length() || 0.01;
  node.position.set((ix + ox) / 2, (iy + oy) / 2, (iz + oz) / 2);
  node.scale.set(length, 1, 1);
  node.quaternion.setFromUnitVectors(UNIT_X, armDirection.divideScalar(length));
}

/** Moves the body, wheels and suspension arms to a pose from the suspension model. */
export function poseCarRig(rig, pose) {
  const { chassisGroup, corners } = rig.userData;
  chassisGroup.position.y = pose.chassisHeave;
  chassisGroup.rotation.x = pose.chassisPitch;
  chassisGroup.rotation.z = pose.chassisRoll;
  corners.forEach(({ corner, upright, steer, arms }, i) => {
    const wheelY = corner.y + pose.wheelOffsets[i];
    upright.position.y = wheelY;
    if (corner.isFront) steer.rotation.y = pose.steerAngle;
    for (const { node, ends } of arms) {
      const [ix, iy, iz, ox, oy, oz] = ends;
      const innerX = corner.side * ix;
      const innerZ = corner.z + iz;
      const chassisY = corner.y + iy + pose.chassisHeave - pose.chassisPitch * innerZ + pose.chassisRoll * innerX;
      placeArm(node, innerX, chassisY, innerZ, corner.side * ox, wheelY + oy, corner.z + oz);
    }
  });
}
