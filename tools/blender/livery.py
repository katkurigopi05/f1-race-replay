"""Paint scheme: straight cuts through the bodywork that give each side its own material.

The replay tints "paint" with the team's colour and "trim" and "accent" with its second and third.
"""

from __future__ import annotations

from dataclasses import dataclass

import bmesh

from shapes import Point


@dataclass(frozen=True)
class Cut:
    """Faces of `source` on one `piece` of bodywork, beyond the plane along `normal`, become `target`."""

    piece: str
    source: str
    target: str
    point: Point
    normal: Point


def _with_stripe(piece, target, width, point, normal):
    """A change from paint to `target` with an accent stripe along the edge."""
    length = sum(n * n for n in normal) ** 0.5
    inside = tuple(p + n / length * width for p, n in zip(point, normal))
    return [Cut(piece, "paint", "accent", point, normal), Cut(piece, "accent", target, inside, normal)]


F1_CUTS = [
    *_with_stripe("tub", "trim", 0.045, (0, 0.25, 2.30), (0, 0.30, 1)),  # tip of the nose
    *_with_stripe("pod", "trim", 0.014, (0, 0.345, -0.30), (0, -1, 0.10)),  # lower half of the sidepods
    *_with_stripe("cover", "trim", 0.045, (0, 0.80, -0.92), (0, -0.55, -1)),  # slash behind the airbox
]

SAFETY_CAR_CUTS = [
    Cut("cabin", "glass", "paint", (0, 1.150, 0), (0, 1, 0)),  # roof
    Cut("body", "paint", "accent", (0, 0.40, 0), (0, -1, -0.045)),  # stripe along the sills
    Cut("body", "accent", "trim", (0, 0.30, 0), (0, -1, -0.045)),
]


def paint(work: bmesh.types.BMesh, looks: list[str], pieces: list[str], cuts: list[Cut], to_blender) -> None:
    """Splits the mesh along the cuts. `looks` and `pieces` name the material and "piece" numbers."""
    piece_of = work.faces.layers.int["piece"]
    for cut in cuts:
        source, target, piece = looks.index(cut.source), looks.index(cut.target), pieces.index(cut.piece)
        affected = lambda: [f for f in work.faces if f.material_index == source and f[piece_of] == piece]
        faces = affected()
        geometry = [*faces, *{e for f in faces for e in f.edges}, *{v for f in faces for v in f.verts}]
        point, normal = to_blender(*cut.point), to_blender(*cut.normal)
        bmesh.ops.bisect_plane(work, geom=geometry, plane_co=point, plane_no=normal, dist=1e-5)
        for face in affected():
            if sum((c - p) * n for c, p, n in zip(face.calc_center_median(), point, normal)) > 0:
                face.material_index = target
