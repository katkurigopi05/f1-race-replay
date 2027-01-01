#pragma once
#include "cars.hpp"

namespace f1 {

/** The silver safety car with its flashing amber light bar. Its bodywork comes from the car model. */
class SafetyCar {
 public:
  explicit SafetyCar(gfx::Node& parent);

  /** Takes its own parts from the car model and leaves out those of the F1 cars. */
  void setParts(const std::vector<CarPart>& parts);
  /** @param radians how far the wheels turned since the last frame */
  void roll(double radians);
  void flash(bool isBright);
  bool isBright() const { return isBright_; }

  gfx::NodePtr group;
  Vec3 forward{0, 0, 1};
  double speedKph = 0;
  static constexpr double kLampRange = 35, kLampDecay = 1.5, kLampHeight = 1.6;

 private:
  static void addPart(gfx::Node& node, const CarPart& part);

  gfx::NodePtr bodywork_;
  std::vector<gfx::NodePtr> wheels_;
  gfx::MaterialPtr lights_;
  double spin_ = 0;
  bool isBright_ = false;
};

}  // namespace f1
