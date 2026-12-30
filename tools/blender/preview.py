"""Quick renders of the car models, to judge their shape without starting the replay."""

import math

import bpy

# Where each node of the rig stands: position, turned round, tilt
PLACES = {
    "drs": [((0.0, 0.832, -2.345), 0, 0.52)],
    "wheelFront": [((0.88, 0.35, 1.72), 0, 0), ((-0.88, 0.35, 1.72), math.pi, 0)],
    "ductFront": [((0.88, 0.35, 1.72), 0, 0), ((-0.88, 0.35, 1.72), math.pi, 0)],
    "wheelRear": [((0.90, 0.36, -1.78), 0, 0), ((-0.90, 0.36, -1.78), math.pi, 0)],
    "safetyWheel": [((x, 0.345, z), 0 if x > 0 else math.pi, 0) for x in (0.83, -0.83) for z in (1.42, -1.32)],
}
LOOKS = {
    # colour, metalness, roughness, clear coat
    "paint": ((0.62, 0.012, 0.012), 0.2, 0.35, 1), "trim": ((0.018, 0.018, 0.024), 0.2, 0.35, 1), "accent": ((0.85, 0.85, 0.85), 0, 0.3, 1),
    "drs": ((0.62, 0.012, 0.012), 0.2, 0.35, 1), "helmet": ((0.8, 0.55, 0.05), 0, 0.25, 1), "visor": ((0.01, 0.012, 0.016), 0.6, 0.08, 1),
    "carbon": ((0.012, 0.013, 0.015), 0.3, 0.42, 0.3), "dark": ((0.004, 0.004, 0.005), 0, 0.8, 0), "rubber": ((0.012, 0.012, 0.013), 0, 0.75, 0),
    "rim": ((0.16, 0.17, 0.19), 0.9, 0.3, 0), "cover": ((0.014, 0.015, 0.018), 0.4, 0.4, 0.4), "band": ((0.8, 0.55, 0.0), 0, 0.6, 0), "brake": ((0.25, 0.005, 0.005), 0, 0.4, 0),
    "glass": ((0.01, 0.014, 0.02), 0.4, 0.06, 1), "lamp": ((0.9, 0.9, 0.95), 0, 0.2, 1), "beacon": ((1.0, 0.35, 0.0), 0, 0.3, 0),
}
SAFETY_CAR_LOOKS = {"paint": ((0.42, 0.44, 0.46), 0.7, 0.3, 1), "accent": ((0.6, 0.01, 0.01), 0, 0.3, 1)}
VIEWS = {
    # camera, target, lens
    "front": ((4.3, 1.75, 5.6), (0, 0.32, 0.25), 58),
    "side": ((8.6, 1.1, 0.0), (0, 0.42, 0.0), 58),
    "rear": ((-3.6, 1.9, -5.8), (0, 0.38, -0.3), 58),
    "top": ((0.01, 9.0, 0.0), (0, 0, 0.0), 58),
}


def to_blender(x, y, z):
    return (x, -z, y)


def dress(obj):
    node, look = obj.name.split("__")
    color, metalness, roughness, coat = (SAFETY_CAR_LOOKS.get(look) if node == "safety" else None) or LOOKS[look]
    material = obj.data.materials[0]
    material.use_nodes = True
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metalness
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Coat Weight"].default_value = coat


def place(objects):
    """Dresses one car and puts copies of its moving parts where the rig holds them."""
    shown = []
    for obj in objects:
        dress(obj)
        spots = PLACES.get(obj.name.split("__")[0])
        shown.extend([obj] if not spots else (moved_copy(obj, *spot) for spot in spots))
    return shown


def moved_copy(obj, position, turn, tilt):
    copy = obj.copy()
    copy.location = to_blender(*position)
    copy.rotation_euler = (tilt, 0, turn)
    bpy.context.collection.objects.link(copy)
    return copy


def light(scene):
    bpy.ops.mesh.primitive_plane_add(size=60)
    ground = bpy.data.materials.new("ground")
    ground.use_nodes = True
    ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.16, 0.17, 1)
    ground.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    bpy.context.object.data.materials.append(ground)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = 0.03
    sun.rotation_euler = (0.75, 0.25, 0.6)
    bpy.context.collection.objects.link(sun)
    scene.world = scene.world or bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.85, 1)


def render(cars, folder):
    folder.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    shown = {name: place(objects) for name, objects in cars.items()}
    models = [obj for obj in bpy.context.collection.objects if obj.type == "MESH"]
    light(scene)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    target = bpy.data.objects.new("target", None)
    for obj in (camera, target):
        bpy.context.collection.objects.link(obj)
    camera.constraints.new("TRACK_TO").target = target
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 620
    for name, objects in shown.items():
        for obj in models:
            obj.hide_render = obj not in objects
        for view, (position, aim, lens) in VIEWS.items():
            camera.location, target.location, camera.data.lens = to_blender(*position), to_blender(*aim), lens
            scene.render.filepath = str(folder / f"{name}-{view}.png")
            bpy.ops.render.render(write_still=True)
