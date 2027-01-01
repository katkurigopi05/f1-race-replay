"""Shapes for the car models, as plain vertex and face lists.

Coordinates follow the replay: +Z is the nose, +Y is up, X is width, in metres. A mesh is a
(vertices, faces) pair, and a Model collects meshes under "<node>__<material>" names.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass

Point = tuple[float, float, float]
Mesh = tuple[list[Point], list[tuple[int, ...]]]


class Model:
    def __init__(self) -> None:
        self.parts: dict[str, list[Mesh]] = defaultdict(list)

    def add(self, name: str, *meshes: Mesh) -> None:
        self.parts[name].extend(meshes)

    def add_both_sides(self, name: str, *meshes: Mesh) -> None:
        self.add(name, *meshes, *(mirrored(m) for m in meshes))


def mirrored(mesh: Mesh) -> Mesh:
    vertices, faces = mesh
    return [(-x, y, z) for x, y, z in vertices], [tuple(reversed(f)) for f in faces]


def moved(mesh: Mesh, dx=0.0, dy=0.0, dz=0.0) -> Mesh:
    return [(x + dx, y + dy, z + dz) for x, y, z in mesh[0]], mesh[1]


def blend(keys, steps):
    """Catmull-Rom interpolation between key tuples of numbers."""
    out = []
    for i in range(len(keys) - 1):
        p0, p1, p2, p3 = keys[max(i - 1, 0)], keys[i], keys[i + 1], keys[min(i + 2, len(keys) - 1)]
        for k in range(steps):
            t = k / steps
            out.append(tuple(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3)
                for a, b, c, d in zip(p0, p1, p2, p3)
            ))
    return [*out, tuple(keys[-1])]


def curve(points, at):
    """Value at `at` of a smooth curve through (position, value) points in rising order."""
    if at <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if at <= x1:
            t = (at - x0) / (x1 - x0)
            return y0 + (y1 - y0) * t * t * (3 - 2 * t)
    return points[-1][1]


def loft(rings, *, caps=(True, True), closed=True) -> Mesh:
    """Skins rings that all have the same number of points."""
    count = len(rings[0])
    vertices = [p for ring in rings for p in ring]
    faces = [
        (r * count + i, r * count + (i + 1) % count, (r + 1) * count + (i + 1) % count, (r + 1) * count + i)
        for r in range(len(rings) - 1) for i in range(count if closed else count - 1)
    ]
    if caps[0]:
        faces.append(tuple(reversed(range(count))))
    if caps[1]:
        faces.append(tuple(range((len(rings) - 1) * count, len(rings) * count)))
    return vertices, faces


@dataclass(frozen=True)
class Section:
    """A cross-section of the body: a rounded shape whose top and bottom halves can differ.

    `y` is the height of its widest line, `up` and `down` its reach from there, `half` its half
    width. Higher powers give squarer corners. `lean` moves the top outwards and the bottom inwards.
    """

    z: float
    y: float
    up: float
    down: float
    half: float
    power_up: float = 2.5
    power_down: float = 2.5
    lean: float = 0.0
    x: float = 0.0

    def ring(self, count: int) -> list[Point]:
        out = []
        for i in range(count):
            a = math.tau * i / count
            c, s = math.cos(a), math.sin(a)
            power = self.power_up if s >= 0 else self.power_down
            rise = math.copysign(abs(s) ** (2 / power), s)
            across = math.copysign(abs(c) ** (2 / power), c)
            out.append((self.x + self.half * across + self.lean * rise, self.y + rise * (self.up if s >= 0 else self.down), self.z))
        return out


def body(sections: list[Section], steps=6, count=48, caps=(True, True)) -> Mesh:
    """A smooth body through cross-sections."""
    keys = [tuple(vars(s).values()) for s in sections]
    return loft([Section(*key).ring(count) for key in blend(keys, steps)], caps=caps)


def top_of(mesh: Mesh, x: float, z: float) -> Point:
    """The highest point of a mesh straight above or below (x, z)."""
    best = -math.inf
    vertices, faces = mesh
    for face in faces:
        for a, b, c in ((vertices[face[0]], vertices[face[i]], vertices[face[i + 1]]) for i in range(1, len(face) - 1)):
            area = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
            if abs(area) < 1e-12:
                continue
            u = ((x - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (z - a[2])) / area
            v = ((b[0] - a[0]) * (z - a[2]) - (x - a[0]) * (b[2] - a[2])) / area
            if u >= -1e-9 and v >= -1e-9 and u + v <= 1 + 1e-9:
                best = max(best, a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1]))
    if best == -math.inf:
        raise ValueError(f"nothing at x={x}, z={z}")
    return (x, best, z)


def side_of(mesh: Mesh, y: float, z: float) -> Point:
    """The outermost point on the left side of a mesh, level with (y, z)."""
    vertices, faces = mesh
    turned = ([(vy, vx, vz) for vx, vy, vz in vertices], faces)  # its side becomes its top
    height, x, along = top_of(turned, y, z)
    return x, height, along


def tube(path, radius, sides=10, flatten=1.0) -> Mesh:
    """A round or flattened bar along a path. `radius` may be a list with one value per point."""
    rings = []
    for i, centre in enumerate(path):
        before, after = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        along = unit(tuple(b - a for a, b in zip(before, after)))
        up = (0, 1, 0) if abs(along[1]) < 0.9 else (0, 0, 1)
        side = unit(cross(along, up))
        lift = cross(side, along)
        r = radius[i] if isinstance(radius, (list, tuple)) else radius
        rings.append([
            tuple(c + r * (math.cos(a) * s + math.sin(a) * flatten * u) for c, s, u in zip(centre, side, lift))
            for a in (math.tau * k / sides for k in range(sides))
        ])
    return loft(rings)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(v):
    length = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / length for c in v)


# Aerofoil: (share of the chord, height as a share of the thickness)
_FOIL = [
    (1, 0.04), (0.8, 0.28), (0.6, 0.45), (0.4, 0.54), (0.2, 0.48), (0.08, 0.33), (0.02, 0.16),
    (0, 0), (0.02, -0.16), (0.08, -0.33), (0.2, -0.46), (0.4, -0.46), (0.6, -0.34), (0.8, -0.18), (1, -0.04),
]


def wing(stations, steps=5, camber=0.08) -> Mesh:
    """An aerofoil across the car, hollow side up.

    Station: (x, y and z of the leading edge, chord, angle in radians, thickness, roll in radians).
    """
    rings = []
    for x, y, z, chord, angle, thickness, roll in blend(stations, steps):
        ring = []
        for along, height in _FOIL:
            u = along * chord
            v = height * thickness - camber * chord * 4 * along * (1 - along)
            lift = v * math.cos(angle) + u * math.sin(angle)
            ring.append((x - lift * math.sin(roll), y + lift * math.cos(roll), z - u * math.cos(angle) + v * math.sin(angle)))
        rings.append(ring)
    return loft(rings)


def sheet(rows, thickness) -> Mesh:
    """A thin curved panel from a grid of points, `thickness` deep below the surface."""
    count = len(rows[0])
    return loft([[*row, *((x, y - thickness, z) for x, y, z in reversed(row))] for row in rows] if count else [])


def upright(rows, thickness) -> Mesh:
    """An upright panel. Row: (x, y, front z, back z), from the bottom up."""
    t = thickness / 2
    return loft([[(x + t, y, front), (x + t, y, back), (x - t, y, back), (x - t, y, front)] for x, y, front, back in rows])


def outline_plate(outline, x, thickness) -> Mesh:
    """An upright plate from a (z, y) outline."""
    return loft([[(x + s * thickness / 2, y, z) for z, y in outline] for s in (-1, 1)])


def box(centre, size) -> Mesh:
    (x, y, z), (w, h, d) = centre, size
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    return loft([[(x + a * w / 2, y + b * h / 2, z + s * d / 2) for a, b in corners] for s in (-1, 1)])


def ellipsoid(centre, radii, rows=12, count=20) -> Mesh:
    rings = []
    for r in range(1, rows):
        a = math.pi * r / rows
        rings.append([
            (centre[0] + radii[0] * math.sin(a) * math.cos(b), centre[1] - radii[1] * math.cos(a), centre[2] + radii[2] * math.sin(a) * math.sin(b))
            for b in (math.tau * k / count for k in range(count))
        ])
    return loft(rings)


def lathe(profile, segments, start=0.0, sweep=math.tau) -> Mesh:
    """Spins an (x, radius) profile around the X axis, all the way round or part of it."""
    is_full = sweep >= math.tau - 1e-6
    steps = segments if is_full else segments + 1
    rings = [
        [(x, r * math.cos(a), r * math.sin(a)) for x, r in profile]
        for a in (start + sweep * k / segments for k in range(steps))
    ]
    vertices = [p for ring in rings for p in ring]
    count = len(profile)
    faces = [
        (k * count + i, k * count + i + 1, (k + 1) % steps * count + i + 1, (k + 1) % steps * count + i)
        for k in range(segments) for i in range(count - 1)
    ]
    return vertices, faces
