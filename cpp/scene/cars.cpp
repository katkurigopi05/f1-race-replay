#include "cars.hpp"

namespace f1 {

using gfx::Color;
using gfx::hex;
using gfx::Material;
using gfx::Node;
using gfx::NodePtr;

namespace {

constexpr Vec3 kDrsPivot{0, 0.832, -2.345};
constexpr double kDrsClosed = 0.52, kDrsOpen = 0.06;
constexpr double kCloseUpShare = 0.2;
// Lamps are brighter than white, so they glow
constexpr double kLampRadiance = 5, kDrsOpenGlow = 1.8;
constexpr uint32_t kTyreColors[] = {0xff2d20, 0xffd500, 0xf4f4f6, 0x2ecc71, 0x0a84ff};  // soft, medium, hard, intermediate, wet

/** A suspension arm of a left wheel, in metres from the wheel's centre; x is from the middle of the car. */
struct Arm {
  Vec3 chassis, wheel;
};
constexpr std::array<Arm, 6> kFrontArms{{
    {{0.13, 0.14, 0.24}, {0.715, 0.135, 0.01}},  // upper wishbone
    {{0.17, 0.17, -0.3}, {0.715, 0.135, -0.01}},
    {{0.12, -0.05, 0.22}, {0.73, -0.125, 0.01}},  // lower wishbone
    {{0.17, -0.02, -0.34}, {0.73, -0.125, -0.01}},
    {{0.16, 0.15, -0.05}, {0.7, -0.1, 0}},  // pushrod
    {{0.13, 0.05, 0.12}, {0.72, 0.045, 0.11}},  // track rod
}};
constexpr std::array<Arm, 6> kRearArms{{
    {{0.1, 0.11, 0.26}, {0.61, 0.135, 0.01}},  // upper wishbone
    {{0.07, 0.13, -0.2}, {0.61, 0.135, -0.01}},
    {{0.12, -0.12, 0.28}, {0.62, -0.13, 0.01}},  // lower wishbone
    {{0.08, -0.1, -0.22}, {0.62, -0.13, -0.01}},
    {{0.12, 0.02, 0.1}, {0.6, 0.11, 0.02}},  // pullrod
    {{0.06, 0, 0}, {0.62, 0, 0}},  // driveshaft
}};

NodePtr childAt(Node& parent, Vec3 position = {}) {
  const NodePtr node = parent.addGroup();
  node->position = position;
  return node;
}

NodePtr addSelectionRing(Node& parent) {
  gfx::Geometry ring = gfx::ring(3.05, 3.22, 64);
  ring.transform(gfx::compose({}, gfx::axisAngle({1, 0, 0}, -kPi / 2), {1, 1, 1}));
  const NodePtr node = parent.addMesh(gfx::share(std::move(ring)), gfx::share(Material{.shading = gfx::Shading::Unlit, .color = hex(0x00e5ff), .opacity = 0.85, .side = gfx::Side::Double, .isTransparent = true}));
  node->position.y = 0.05;
  node->isVisible = false;
  return node;
}

}  // namespace

// ---- One car ----

double carSizeFor(CameraMode mode, double setting) {
  return isCloseUp(mode) ? 1 + (setting - 1) * kCloseUpShare : setting;
}

CarRig::CarRig(Node& parent, const Livery& livery, NodePtr shadow) : group(parent.addGroup()), contactShadow(std::move(shadow)), chassis_(group->addGroup()), drs_(childAt(*chassis_, kDrsPivot)) {
  for (const WheelCorner& c : kWheelCorners) {
    Corner corner;
    corner.upright = childAt(*group, {c.x, c.y, c.z});
    corner.steer = corner.upright->addGroup();
    corner.spin = corner.steer->addGroup();
    corner.face = corner.spin->addGroup();
    corner.duct = corner.steer->addGroup();
    // The wheel and brake duct are modelled for the left side; turn them round on the right
    if (c.side < 0) corner.face->rotation = corner.duct->rotation = gfx::axisAngle({0, 1, 0}, kPi);
    for (NodePtr& arm : corner.arms) arm = group->addGroup();
    corners_.push_back(corner);
  }
  ring_ = addSelectionRing(*group);
  if (contactShadow) group->add(contactShadow);
  const auto set = [&](Tint tint, uint32_t color) { colors_[size_t(tint)] = hex(color); };
  set(Tint::Paint, livery.paint);
  set(Tint::Trim, livery.trim);
  set(Tint::Accent, livery.accent);
  set(Tint::Helmet, livery.helmet);
  setTyre(-1);
  setBraking(false);
  setDrsOpen(false);
}

void CarRig::placeArm(Node& arm, Vec3 inner, Vec3 outer) {
  const Vec3 across = outer - inner;
  const double span = length(across) > 0 ? length(across) : 0.01;
  arm.position = (inner + outer) * 0.5;
  arm.scale = {span, 1, 1};
  arm.rotation = gfx::between({1, 0, 0}, across * (1 / span));
}

void CarRig::pose(const SuspensionPose& p) {
  chassis_->position.y = p.chassisHeave;
  chassis_->rotation = gfx::euler(p.chassisPitch, 0, p.chassisRoll);
  for (size_t i = 0; i < corners_.size(); i++) {
    const WheelCorner& c = kWheelCorners[i];
    const Corner& corner = corners_[i];
    const double wheelY = c.y + p.wheelOffsets[i];
    corner.upright->position.y = wheelY;
    if (c.isFront) corner.steer->rotation = gfx::axisAngle({0, 1, 0}, p.steerAngle);
    for (size_t k = 0; k < corner.arms.size(); k++) {
      const Arm& arm = (c.isFront ? kFrontArms : kRearArms)[k];
      const double innerX = c.side * arm.chassis.x, innerZ = c.z + arm.chassis.z;
      const double chassisY = c.y + arm.chassis.y + p.chassisHeave - p.chassisPitch * innerZ + p.chassisRoll * innerX;
      placeArm(*corner.arms[k], {innerX, chassisY, innerZ}, {c.side * arm.wheel.x, wheelY + arm.wheel.y, c.z + arm.wheel.z});
    }
  }
}

void CarRig::spinWheels(double radians) {
  spin_ = std::fmod(spin_ + radians, 2 * kPi);
  for (const Corner& corner : corners_) corner.spin->rotation = gfx::axisAngle({1, 0, 0}, spin_);
}

void CarRig::setDrsOpen(bool isOpen) {
  drs_->rotation = gfx::axisAngle({1, 0, 0}, isOpen ? kDrsOpen : kDrsClosed);
  colors_[size_t(Tint::Drs)] = isOpen ? hex(0x1eea68) * kDrsOpenGlow : colors_[size_t(Tint::Paint)];
}

void CarRig::setBraking(bool isBraking) { colors_[size_t(Tint::Brake)] = isBraking ? hex(0xff1a1a) * kLampRadiance : hex(0x2a0505); }

void CarRig::setTyre(int compound) { colors_[size_t(Tint::Band)] = hex(compound >= 0 && compound < int(std::size(kTyreColors)) ? kTyreColors[compound] : 0xcccccc); }

std::vector<const Node*> CarRig::anchors(Anchor anchor) const {
  if (anchor == Anchor::Chassis) return {chassis_.get()};
  if (anchor == Anchor::Drs) return {drs_.get()};
  std::vector<const Node*> out;
  for (size_t i = 0; i < corners_.size(); i++) {
    const Corner& c = corners_[i];
    const bool isFront = kWheelCorners[i].isFront;
    if (anchor == (isFront ? Anchor::WheelFront : Anchor::WheelRear)) out.push_back(c.face.get());
    if (anchor == Anchor::DuctFront && isFront) out.push_back(c.duct.get());
    if (anchor != Anchor::Arm) continue;
    for (const NodePtr& arm : c.arms) out.push_back(arm.get());
  }
  return out;
}

// ---- Every car ----

void CarFleet::setRigs(std::vector<const CarRig*> rigs) {
  rigs_ = std::move(rigs);
  rebuild();
}

void CarFleet::setParts(std::vector<CarPart> parts) {
  parts_ = std::move(parts);
  // The car model also holds the safety car, whose parts have no place on these skeletons
  std::erase_if(parts_, [](const CarPart& p) { return p.anchor == Anchor::Safety || p.anchor == Anchor::SafetyWheel; });
  rebuild();
}

void CarFleet::rebuild() {
  group_->clear();
  meshes_.clear();
  if (rigs_.empty()) return;
  for (const CarPart& part : parts_) {
    auto copies = gfx::Instances::withCapacity(int(rigs_.size() * rigs_[0]->anchors(part.anchor).size()), part.tint != Tint::None);
    copies.count = 0;
    const bool isHidden = part.tint == Tint::Band || part.tint == Tint::Brake;  // too small to cast a shadow
    meshes_.push_back(gfx::shadowed(group_->addInstances(part.geometry, part.material, std::move(copies)), !isHidden));
  }
}

void CarFleet::update() {
  for (const CarRig* rig : rigs_) {
    if (rig->group->isVisible) rig->group->updateWorld();
  }
  for (size_t i = 0; i < parts_.size() && i < meshes_.size(); i++) {
    gfx::Instances& copies = *meshes_[i]->mesh->instances;
    int slot = 0;
    for (const CarRig* rig : rigs_) {
      if (!rig->group->isVisible) continue;
      for (const Node* node : rig->anchors(parts_[i].anchor)) {
        copies.setMatrix(slot, node->world);
        if (parts_[i].tint != Tint::None) copies.setColor(slot, rig->color(parts_[i].tint));
        slot++;
      }
    }
    copies.count = slot;
    copies.markChanged();
  }
}

int CarFleet::pick(const gfx::Ray& ray) const {
  int best = -1;
  double nearest = 1e30;
  for (size_t i = 0; i < rigs_.size(); i++) {
    if (!rigs_[i]->group->isVisible) continue;
    for (const CarPart& part : parts_) {
      for (const Node* node : rigs_[i]->anchors(part.anchor)) {
        const gfx::Mat4 toLocal = gfx::inverse(node->world);
        const auto t = part.geometry->intersect({gfx::transformPoint(toLocal, ray.origin), gfx::transformVector(toLocal, ray.direction)});
        if (!t || *t >= nearest) continue;
        nearest = *t;
        best = int(i);
      }
    }
  }
  return best;
}

}  // namespace f1
