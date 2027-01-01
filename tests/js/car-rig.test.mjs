import assert from "node:assert/strict";
import { registerHooks } from "node:module";
import { test } from "node:test";

// The page finds Three.js through its import map; Node needs telling
const THREE_URL = new URL("../../src/web/static/vendor/three/three.module.js", import.meta.url).href;
registerHooks({ resolve: (name, context, next) => (name === "three" ? { url: THREE_URL, shortCircuit: true } : next(name, context)) });
const { Vector3 } = await import("three");
const { carSizeFor, isCloseUpCamera, makeCarRig, poseCarRig } = await import("../../src/web/static/car-rig.js");

const LIVERY = { paint: "#0000ff", trim: 0x111111, accent: 0xffffff, helmet: 0xffff00 };
const pose = (overrides = {}) => ({ chassisHeave: 0, chassisPitch: 0, chassisRoll: 0, wheelOffsets: [0, 0, 0, 0], steerAngle: 0, ...overrides });

/** Both ends of a suspension arm, which is one metre long along X before it is stretched. */
function endsOf(arm) {
  arm.updateMatrix();
  return [-0.5, 0.5].map((x) => new Vector3(x, 0, 0).applyMatrix4(arm.matrix));
}
const posed = (overrides) => {
  const rig = makeCarRig(LIVERY);
  poseCarRig(rig, pose(overrides));
  return rig.userData;
};

test("cars are near life size up close and follow the slider from afar", () => {
  assert.equal(carSizeFor("orbit", 2.2), 2.2);
  assert.equal(carSizeFor("chase", 1), 1);
  assert.ok(carSizeFor("chase", 2.2) < 1.3 && carSizeFor("onboard", 5) > carSizeFor("onboard", 2));
  assert.deepEqual(["orbit", "chase", "onboard", "heli", "top"].filter(isCloseUpCamera), ["chase", "onboard"]);
});

test("every part of the car has a place on the rig", () => {
  const { anchors, colors } = makeCarRig(LIVERY).userData;
  const places = Object.fromEntries(Object.entries(anchors).map(([name, nodes]) => [name, nodes.length]));
  assert.deepEqual(places, { chassis: 1, drs: 1, wheelFront: 2, wheelRear: 2, ductFront: 2, arm: 24 });
  assert.equal(colors.paint.getHex(), 0x0000ff);
});

test("suspension arms reach from the body to the wheel on both sides", () => {
  const { corners } = posed();
  for (const { corner, arms } of corners) {
    for (const { node } of arms) {
      const [inner, outer] = endsOf(node);
      assert.ok(Math.abs(inner.x) < 0.2 && Math.abs(outer.x) > 0.55, "inner end at the body, outer end at the wheel");
      assert.equal(Math.sign(outer.x), corner.side);
      assert.ok(Math.hypot(outer.y - corner.y, outer.z - corner.z) < 0.25, "ends inside the wheel");
    }
  }
});

test("a bump lifts the wheel end of the arms and leaves the body end", () => {
  const [still] = posed().corners;
  const [bumped] = posed({ wheelOffsets: [0.04, 0, 0, 0] }).corners;
  still.arms.forEach(({ node }, i) => {
    const [inner, outer] = endsOf(node);
    const [innerNow, outerNow] = endsOf(bumped.arms[i].node);
    assert.ok(inner.distanceTo(innerNow) < 1e-9);
    assert.ok(Math.abs(outerNow.y - outer.y - 0.04) < 1e-9);
  });
});

test("only the front wheels steer", () => {
  const { corners } = posed({ steerAngle: 0.2 });
  for (const { corner, steer } of corners) assert.equal(steer.rotation.y, corner.isFront ? 0.2 : 0);
});
