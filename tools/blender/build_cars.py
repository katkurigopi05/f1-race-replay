"""Models the web replay's cars in Blender and exports them as one GLB file.

    uv venv -p 3.13 bvenv && uv pip install --python bvenv/bin/python bpy==5.3.1
    bvenv/bin/python tools/blender/build_cars.py [--preview folder] [--draft]

It also runs inside Blender: blender -b -P tools/blender/build_cars.py

Coordinates follow the replay: +Z is the nose, +Y is up, X is width, in metres. Each exported
object is named "<node>__<material>": the replay attaches it to that node of the car rig and picks
the material by name. Ambient occlusion is baked into the vertex colours.
"""

import math
import sys
from pathlib import Path

import bpy  # must come first: it makes bmesh importable
import bmesh  # isort: skip

sys.path.insert(0, str(Path(__file__).resolve().parent))

import f1_aero  # noqa: E402
import f1_body  # noqa: E402
import livery  # noqa: E402
import preview  # noqa: E402
import safety_car  # noqa: E402
import wheels  # noqa: E402
from shapes import Model  # noqa: E402

OUTPUT = Path(__file__).resolve().parents[2] / "src/web/static/models/cars.glb"
AO_SAMPLES = 64
AO_DISTANCE_M = 0.55
SMOOTH_BELOW_DEG = 40


def f1_car() -> Model:
    model = Model()
    f1_body.add_bodywork(model)
    f1_aero.add_aerodynamics(model)
    wheels.add_f1_wheels(model)
    return model


CARS = {
    "f1-car": (f1_car, livery.F1_CUTS, {}),
    "safety-car": (safety_car.safety_car, livery.SAFETY_CAR_CUTS, safety_car.WHEEL_ARCHES),
}


def to_blender(x, y, z):
    """Replay axes to Blender's Z-up axes; the glTF exporter converts back."""
    return (x, -z, y)


def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def make_mesh(meshes):
    work = bmesh.new()
    for part_vertices, part_faces in meshes:
        vertices = [work.verts.new(to_blender(*v)) for v in part_vertices]
        for face in part_faces:
            work.faces.new([vertices[i] for i in face])
    bmesh.ops.remove_doubles(work, verts=work.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(work, edges=work.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(work, faces=work.faces)
    return work


def create_object(name, work):
    mesh = bpy.data.meshes.new(name)
    work.to_mesh(mesh)
    work.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(bpy.data.materials.new(name.split("__")[1]))
    return obj


def carve(work, cutter_meshes):
    """Cuts closed shapes out of a closed piece of bodywork, such as the wheel arches."""
    body, cutter = (create_object(f"carve__{name}", mesh) for name, mesh in (("body", work), ("cutter", make_mesh(cutter_meshes))))
    select_only(body)
    cut = body.modifiers.new("cut", "BOOLEAN")
    cut.object, cut.operation, cut.solver = cutter, "DIFFERENCE", "EXACT"
    bpy.ops.object.modifier_apply(modifier=cut.name)
    carved = bmesh.new()
    carved.from_mesh(body.data)
    for obj in (body, cutter):
        bpy.data.objects.remove(obj)
    return carved


def paint_pieces(meshes, cuts, holes):
    """Puts the pieces that the livery cuts into one mesh, then paints it. Returns it and its looks."""
    looks = sorted({look for look, _ in meshes} | {c.source for c in cuts} | {c.target for c in cuts})
    pieces = sorted({piece for _, piece in meshes})
    whole = bmesh.new()
    for (look, piece), parts in meshes.items():
        part = make_mesh(parts)
        if piece in holes:
            part = carve(part, holes[piece])
        numbers = part.faces.layers.int.new("piece")
        for face in part.faces:
            face.material_index = looks.index(look)
            face[numbers] = pieces.index(piece)
        shared = bpy.data.meshes.new("piece")
        part.to_mesh(shared)
        part.free()
        whole.from_mesh(shared)
    livery.paint(whole, looks, pieces, cuts, to_blender)
    return whole, looks


def create_objects(model, cuts, holes):
    """One object per node and material. Parts are named "<node>__<material>", with "@<piece>" when the livery cuts them."""
    meshes_by_node = {}
    for name, meshes in model.parts.items():
        node, look = name.split("__")
        look, _, piece = look.partition("@")
        meshes_by_node.setdefault(node, {})[look, piece] = meshes
    objects = []
    for node, meshes in meshes_by_node.items():
        whole, looks = paint_pieces(meshes, [c for c in cuts if any(piece == c.piece for _, piece in meshes)], holes)
        for index, look in enumerate(looks):
            part = whole.copy()
            bmesh.ops.delete(part, geom=[f for f in part.faces if f.material_index != index], context="FACES")
            for face in part.faces:
                face.material_index = 0
            objects.append(create_object(f"{node}__{look}", part))
        whole.free()
    return objects


def finish(obj):
    """Smooth shading with hard edges, UVs in metres, and room for the baked occlusion."""
    select_only(obj)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(SMOOTH_BELOW_DEG))
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=1.0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    colors = obj.data.color_attributes
    colors.new("AO", "FLOAT_COLOR", "POINT")
    colors.active_color = colors["AO"]
    colors.render_color_index = 0


def bake_occlusion(objects, samples):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.render.bake.target = "VERTEX_COLORS"
    scene.world = scene.world or bpy.data.worlds.new("World")
    scene.world.light_settings.distance = AO_DISTANCE_M
    # Every node is modelled around its own origin, so its parts only shade each other
    for node in sorted({obj.name.split("__")[0] for obj in objects}):
        for obj in objects:
            obj.hide_render = obj.name.split("__")[0] != node
        for obj in objects:
            if obj.hide_render:
                continue
            select_only(obj)
            bpy.ops.object.bake(type="AO")


def export(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", export_yup=True, export_apply=True,
        export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False,
        export_materials="EXPORT",
    )


def report(name, objects):
    triangles = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objects}
    print(name, "triangles", sum(triangles.values()), triangles)


def main():
    args = sys.argv[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cars = {}
    for name, (make_model, cuts, holes) in CARS.items():
        cars[name] = create_objects(make_model(), cuts, holes)
        for obj in cars[name]:
            finish(obj)
        report(name, cars[name])
    if "--draft" not in args:
        bake_occlusion([obj for objects in cars.values() for obj in objects], AO_SAMPLES)
        export(OUTPUT)
    if "--preview" in args:
        preview.render(cars, Path(args[args.index("--preview") + 1]))


if __name__ == "__main__":
    main()
