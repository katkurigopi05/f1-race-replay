#include "camera_rig.hpp"

namespace f1 {

namespace {

constexpr double kFollowShare = 0.8, kOrbitBehindM = 12, kOrbitAboveM = 5;
constexpr double kFollowJumpM = 25;  // further than this in one frame is a jump along the timeline

}  // namespace

CameraRig::CameraRig() {
  camera.position = {0, 620, 780};
  camera.lookAt({});
}

void CameraRig::setMode(CameraMode mode, double circuitSpan) {
  mode_ = mode;
  controls.isEnabled = isFree();
  if (mode != CameraMode::Top) return;
  controls.target = {};
  camera.position = {0, circuitSpan * 1.05, 0.1};
  controls.update();
}

void CameraRig::orbitAround(const CameraSubject& subject, bool isTooClose) {
  controls.target = subject.position;
  if (isTooClose) camera.position = subject.position + subject.forward * (-kOrbitBehindM * subject.scale) + Vec3{0, kOrbitAboveM * subject.scale, 0};
  controls.update();
}

void CameraRig::frameCircuit(Vec3 target, double span) {
  const double away = span * std::max(1.0, 1.85 / camera.aspect);
  controls.target = target;
  camera.position = {target.x, away * 0.62, target.z + away * 0.72};
  controls.update();
}

void CameraRig::glideTo(Vec3 position, Vec3 target, double positionShare, double targetShare) {
  smoothPosition_ = smoothPosition_ + (position - smoothPosition_) * positionShare;
  smoothTarget_ = smoothTarget_ + (target - smoothTarget_) * targetShare;
  camera.position = smoothPosition_;
  camera.lookAt(smoothTarget_);
}

void CameraRig::update(const CameraSubject* subject, double dt) {
  if (!subject || isFree()) return controls.update();
  const Vec3 p = subject->position, f = subject->forward;
  const double share = 1 - std::exp(-8.5 * std::min(dt, 0.1));
  const double size = subject->scale;
  if (mode_ == CameraMode::Chase) {
    // Carry the camera along with the car, so that speed only pulls it back a little
    const Vec3 moved = p - followed_;
    if (length(moved) < kFollowJumpM) {
      smoothPosition_ = smoothPosition_ + moved * kFollowShare;
      smoothTarget_ = smoothTarget_ + moved * kFollowShare;
    }
    glideTo(p + f * (-8.4 * size) + Vec3{0, 2.8 * size, 0}, p + f * (3.5 * size) + Vec3{0, 0.1 * size, 0}, share, share);
  } else if (mode_ == CameraMode::Onboard) {
    // Where the broadcast camera sits, above the airbox, moving a little with the springs
    camera.position = p + Vec3{0, (1.16 + subject->heave * 0.65) * size, 0} + f * (-0.42 * size);
    camera.lookAt(p + f * 30 + Vec3{0, -1.6 * size - subject->pitch * 18, 0});
  } else {
    constexpr double kRadius = 145, kHeight = 82, kTurnPerSecond = 0.16;
    heliAngle_ += dt * kTurnPerSecond;
    glideTo(p + Vec3{std::cos(heliAngle_) * kRadius, kHeight, std::sin(heliAngle_) * kRadius}, p, share * 0.5, share);
  }
  followed_ = p;
}

}  // namespace f1
