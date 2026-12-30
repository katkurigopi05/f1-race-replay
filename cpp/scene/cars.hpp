#pragma once
#include "camera_rig.hpp"
#include "liveries.hpp"
#include "node.hpp"
#include "suspension.hpp"
#include "surface_library.hpp"

namespace f1 {

/** Which part of a car's skeleton a piece of bodywork follows. The last two belong to the safety car. */
enum class Anchor { Chassis, Drs, WheelFront, WheelRear, DuctFront, Arm, Safety, SafetyWheel };
/** Colours that differ from car to car. */
enum class Tint { None, Paint, Trim, Accent, Drs, Helmet, Band, Brake };
constexpr size_t kTintCount = 8;

struct CarPart {
  Anchor anchor;
  Tint tint = Tint::None;
  gfx::GeometryPtr geometry;
  gfx::MaterialPtr material;
  bool isBeacon = false;  // the safety car's flashing lights
};

/** Plain shapes to show when there is no car model. */
std::vector<CarPart> placeholderCarParts(SurfaceLibrary& surfaces);
/** Reads the Blender-built cars (binary glTF). Throws std::runtime_error when it is not usable. */
std::vector<CarPart> loadCarParts(std::span<const uint8_t> glb, SurfaceLibrary& surfaces);

/** Cameras right next to the car they follow. */
inline bool isCloseUp(CameraMode mode) { return mode == CameraMode::Chase || mode == CameraMode::Onboard; }

/**
 * How large to draw the cars. The setting enlarges them so they can be seen from far away; next to
 * a car that would make them overlap, so close cameras use only a small part of it.
 */
double carSizeFor(CameraMode mode, double setting);

/** The moving skeleton of one car, without bodywork. Nose along +Z, roof along +Y. */
class CarRig {
 public:
  CarRig(gfx::Node& parent, const Livery& livery, gfx::NodePtr contactShadow);

  void pose(const SuspensionPose& pose);
  void spinWheels(double radians);
  void setDrsOpen(bool isOpen);
  void setBraking(bool isBraking);
  void setTyre(int compound);
  void setSelected(bool isSelected) { ring_->isVisible = isSelected; }
  void setScale(double scale) { group->scale = {scale, scale, scale}; }

  std::vector<const gfx::Node*> anchors(Anchor anchor) const;
  gfx::Color color(Tint tint) const { return colors_[size_t(tint)]; }
  double wheelSpin() const { return spin_; }

  gfx::NodePtr group, contactShadow;

 private:
  struct Corner {
    gfx::NodePtr upright, steer, spin, face, duct;
    std::array<gfx::NodePtr, 6> arms;
  };
  static void placeArm(gfx::Node& arm, Vec3 inner, Vec3 outer);

  gfx::NodePtr chassis_, drs_, ring_;
  std::vector<Corner> corners_;
  std::array<gfx::Color, kTintCount> colors_;
  double spin_ = 0;
};

/** Draws the bodywork of every car with one call per part. */
class CarFleet {
 public:
  explicit CarFleet(gfx::Node& parent) : group_(parent.addGroup()) {}

  void setRigs(std::vector<const CarRig*> rigs);
  void setParts(std::vector<CarPart> parts);
  /** Copies the skeletons' poses and colours. Call once per frame, after moving them. */
  void update();
  /** Index of the car under the ray, or -1. */
  int pick(const gfx::Ray& ray) const;

 private:
  void rebuild();

  gfx::NodePtr group_;
  std::vector<const CarRig*> rigs_;
  std::vector<CarPart> parts_;
  std::vector<gfx::NodePtr> meshes_;
};

}  // namespace f1
