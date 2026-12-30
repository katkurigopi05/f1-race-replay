#define CGLTF_IMPLEMENTATION
#include <cgltf.h>

#include <map>
#include <stdexcept>

#include "cars.hpp"

namespace f1 {

using gfx::hex;
using gfx::Material;
using gfx::MaterialPtr;

namespace {

const std::map<std::string, Anchor> kAnchors{{"chassis", Anchor::Chassis}, {"drs", Anchor::Drs}, {"wheelFront", Anchor::WheelFront}, {"wheelRear", Anchor::WheelRear}, {"ductFront", Anchor::DuctFront}, {"safety", Anchor::Safety}, {"safetyWheel", Anchor::SafetyWheel}};
const std::map<std::string, Tint> kTints{{"paint", Tint::Paint}, {"trim", Tint::Trim}, {"accent", Tint::Accent}, {"drs", Tint::Drs}, {"helmet", Tint::Helmet}, {"band", Tint::Band}, {"brake", Tint::Brake}};

std::map<std::string, MaterialPtr> makeMaterials(SurfaceLibrary& surfaces, bool hasVertexColors) {
  const auto finish = [&](Material m) {
    m.hasVertexColors = hasVertexColors;
    return gfx::share(std::move(m));
  };
  const auto woven = [&](Material m, const char* surface, double repeat, double strength) {
    surfaces.applyDetail(m, surface, {repeat, repeat});
    m.normalScale = strength;
    return finish(std::move(m));
  };
  // Lacquered paint: a clear, mirror-like coat over a slightly metallic base
  const Material lacquer{.shading = gfx::Shading::Coated, .roughness = 0.36, .metalness = 0.25, .coatRoughness = 0.05};
  const auto coated = [&](uint32_t color, double roughness, double metalness) { return finish({.shading = gfx::Shading::Coated, .color = hex(color), .roughness = roughness, .metalness = metalness, .coatRoughness = 0.05}); };
  return {
      {"paint", finish(lacquer)},
      {"trim", finish(lacquer)},
      {"accent", coated(0xffffff, 0.36, 0)},
      {"drs", finish(lacquer)},
      {"helmet", coated(0xffffff, 0.25, 0.1)},
      {"visor", coated(0x0c0f14, 0.12, 0.6)},
      // The weave repeats every few millimetres; the model's UVs are in metres
      {"carbon", woven({.color = hex(0x17191d), .roughness = 0.55, .metalness = 0.3}, "carbon", 48, 0.3)},
      {"dark", finish({.color = hex(0x07080a), .roughness = 0.8})},
      {"rubber", woven({.color = hex(0x141518)}, "rubber", 4, 0.35)},
      {"rim", finish({.color = hex(0x7a818c), .roughness = 0.3, .metalness = 0.92})},
      {"cover", finish({.color = hex(0x15171b), .roughness = 0.38, .metalness = 0.45})},
      {"band", finish({.roughness = 0.7})},
      {"brake", gfx::share(Material{.shading = gfx::Shading::Unlit})},
      {"glass", coated(0x0b0f15, 0.08, 0.5)},
      {"lamp", coated(0xe8eef5, 0.15, 0.1)},
      {"beacon", gfx::share(Material{.shading = gfx::Shading::Unlit, .color = hex(0xffa000)})},
  };
}

/** One metre long along X, thin and wide like an aerofoil: the skeleton stretches it to length. */
CarPart armPart(MaterialPtr material) {
  gfx::Geometry arm = gfx::cylinder(0.5, 0.5, 1, 8);
  arm.transform(gfx::compose({}, gfx::axisAngle({0, 0, 1}, kPi / 2), {1, 1, 1}));
  arm.transform(gfx::compose({}, {}, {1, 0.02, 0.05}));
  return {Anchor::Arm, Tint::None, gfx::share(std::move(arm)), std::move(material)};
}

gfx::GeometryPtr shifted(gfx::Geometry g, double y, double z) {
  g.translate(0, y, z);
  return gfx::share(std::move(g));
}

/** Reads an attribute as floats, keeping the first `size` values of each vertex. */
std::vector<float> readFloats(const cgltf_accessor* accessor, size_t size) {
  const size_t width = cgltf_num_components(accessor->type);
  std::vector<float> all(accessor->count * width), out;
  if (width < size || cgltf_accessor_unpack_floats(accessor, all.data(), all.size()) != all.size()) throw std::runtime_error("The car model has an unreadable attribute");
  out.reserve(accessor->count * size);
  for (size_t i = 0; i < accessor->count; i++) out.insert(out.end(), all.begin() + long(i * width), all.begin() + long(i * width + size));
  return out;
}

gfx::GeometryPtr readGeometry(const cgltf_primitive& primitive) {
  gfx::Geometry g;
  for (size_t i = 0; i < primitive.attributes_count; i++) {
    const cgltf_attribute& a = primitive.attributes[i];
    if (a.type == cgltf_attribute_type_position) g.positions = readFloats(a.data, 3);
    if (a.type == cgltf_attribute_type_normal) g.normals = readFloats(a.data, 3);
    if (a.type == cgltf_attribute_type_texcoord && a.index == 0) g.uvs = readFloats(a.data, 2);
    if (a.type == cgltf_attribute_type_color && a.index == 0) g.colors = readFloats(a.data, 3);
  }
  if (!primitive.indices || g.positions.empty() || g.normals.size() != g.positions.size()) throw std::runtime_error("The car model has an incomplete mesh");
  g.indices.resize(primitive.indices->count);
  for (size_t i = 0; i < g.indices.size(); i++) g.indices[i] = uint32_t(cgltf_accessor_read_index(primitive.indices, i));
  return gfx::share(std::move(g));
}

}  // namespace

std::vector<CarPart> placeholderCarParts(SurfaceLibrary& surfaces) {
  auto materials = makeMaterials(surfaces, false);
  gfx::Geometry wheel = gfx::cylinder(0.35, 0.35, 0.37, 20);
  wheel.transform(gfx::compose({}, gfx::axisAngle({0, 0, 1}, kPi / 2), {1, 1, 1}));
  const gfx::GeometryPtr tyre = gfx::share(std::move(wheel));
  return {{Anchor::Chassis, Tint::Paint, shifted(gfx::box(0.8, 0.45, 4.6), 0.4, 0.1), materials["paint"]},
          {Anchor::Chassis, Tint::None, shifted(gfx::box(1.8, 0.08, 4.2), 0.14, -0.4), materials["carbon"]},
          {Anchor::WheelFront, Tint::None, tyre, materials["rubber"]},
          {Anchor::WheelRear, Tint::None, tyre, materials["rubber"]},
          {Anchor::Safety, Tint::Paint, shifted(gfx::box(1.9, 0.6, 4.6), 0.5, 0), materials["paint"]},
          armPart(materials["carbon"])};
}

std::vector<CarPart> loadCarParts(std::span<const uint8_t> glb, SurfaceLibrary& surfaces) {
  const cgltf_options options{};
  cgltf_data* raw = nullptr;
  if (cgltf_parse(&options, glb.data(), glb.size(), &raw) != cgltf_result_success) throw std::runtime_error("The car model is not a glTF file");
  const std::unique_ptr<cgltf_data, void (*)(cgltf_data*)> data(raw, cgltf_free);
  if (cgltf_load_buffers(&options, raw, nullptr) != cgltf_result_success || cgltf_validate(raw) != cgltf_result_success) throw std::runtime_error("The car model is damaged");

  auto materials = makeMaterials(surfaces, true);
  std::vector<CarPart> parts;
  for (size_t i = 0; i < data->nodes_count; i++) {
    const cgltf_node& node = data->nodes[i];
    if (!node.mesh || !node.name) continue;
    // Objects are called "<anchor>__<material>" (see tools/blender)
    const std::string name = node.name;
    const size_t split = name.find("__");
    const auto anchor = kAnchors.find(name.substr(0, split));
    const std::string look = split == std::string::npos ? "" : name.substr(split + 2);
    if (anchor == kAnchors.end() || !materials.contains(look)) throw std::runtime_error("Unknown car model part: " + name);
    const auto tint = kTints.find(look);
    for (size_t p = 0; p < node.mesh->primitives_count; p++) parts.push_back({anchor->second, tint == kTints.end() ? Tint::None : tint->second, readGeometry(node.mesh->primitives[p]), materials[look], look == "beacon"});
  }
  if (parts.empty()) throw std::runtime_error("The car model has no parts");
  parts.push_back(armPart(makeMaterials(surfaces, false)["carbon"]));
  return parts;
}

}  // namespace f1
