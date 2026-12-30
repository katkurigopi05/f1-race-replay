#include "safety_car.hpp"

namespace f1 {

namespace {

constexpr double kWheelX = 0.83, kWheelY = 0.345;
constexpr double kAxlesZ[] = {1.42, -1.32};
constexpr uint32_t kBrightLamps = 0xffb300, kDimLamps = 0xff5500;

uint32_t colorOf(Tint tint) {
  if (tint == Tint::Trim) return 0x121418;
  if (tint == Tint::Accent) return 0xd0021b;
  if (tint == Tint::Brake) return 0x5a0808;
  return 0xb9c0c8;
}

}  // namespace

SafetyCar::SafetyCar(gfx::Node& parent) : group(parent.addGroup()), bodywork_(group->addGroup()) { group->isVisible = false; }

void SafetyCar::addPart(gfx::Node& node, const CarPart& part) {
  gfx::MaterialPtr material = part.material;
  if (part.tint != Tint::None) {
    material = std::make_shared<gfx::Material>(*part.material);
    material->color = gfx::hex(colorOf(part.tint));
  }
  gfx::shadowed(node.addMesh(part.geometry, material), true);
}

void SafetyCar::setParts(const std::vector<CarPart>& parts) {
  bodywork_->clear();
  wheels_.clear();
  std::vector<gfx::NodePtr> faces;
  for (const double z : kAxlesZ) {
    for (const double x : {kWheelX, -kWheelX}) {
      wheels_.push_back(bodywork_->addGroup());
      wheels_.back()->position = {x, kWheelY, z};
      faces.push_back(wheels_.back()->addGroup());
      if (x < 0) faces.back()->rotation = gfx::axisAngle({0, 1, 0}, kPi);  // modelled for the left side
    }
  }
  for (const CarPart& part : parts) {
    if (part.isBeacon) lights_ = part.material;
    if (part.anchor == Anchor::Safety) addPart(*bodywork_, part);
    if (part.anchor != Anchor::SafetyWheel) continue;
    for (const gfx::NodePtr& face : faces) addPart(*face, part);
  }
}

void SafetyCar::roll(double radians) {
  spin_ = std::fmod(spin_ + radians, 2 * kPi);
  for (const gfx::NodePtr& wheel : wheels_) wheel->rotation = gfx::axisAngle({1, 0, 0}, spin_);
}

void SafetyCar::flash(bool isBright) {
  isBright_ = isBright;
  if (lights_) lights_->color = gfx::hex(isBright ? kBrightLamps : kDimLamps);
}

}  // namespace f1
