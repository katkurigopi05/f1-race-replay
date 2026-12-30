"""The F1 car's bodywork: nose and tub, sidepods, engine cover, cockpit, halo and mirrors."""

import math

from shapes import Model, Section, blend, body, box, ellipsoid, loft, outline_plate, top_of, tube

# Nose and tub, from the tip back to the gearbox: z, widest height, up, down, half width, corners
TUB = [
    Section(2.70, 0.215, 0.030, 0.030, 0.085, 2.4, 2.4),
    Section(2.66, 0.220, 0.052, 0.050, 0.118, 2.6, 2.6),
    Section(2.45, 0.250, 0.075, 0.070, 0.135, 2.8, 2.8),
    Section(2.10, 0.312, 0.105, 0.095, 0.148, 3.0, 2.8),
    Section(1.72, 0.378, 0.142, 0.118, 0.172, 3.4, 3.0),
    Section(1.30, 0.420, 0.180, 0.140, 0.222, 3.8, 3.0),
    Section(0.95, 0.435, 0.202, 0.165, 0.272, 4.0, 3.0),
    Section(0.55, 0.440, 0.205, 0.200, 0.330, 3.6, 3.0),
    Section(0.10, 0.440, 0.200, 0.230, 0.360, 3.2, 3.0),
    Section(-0.40, 0.430, 0.200, 0.250, 0.350, 2.8, 3.0),
    Section(-1.00, 0.380, 0.190, 0.230, 0.300, 2.4, 3.0),
    Section(-1.60, 0.330, 0.160, 0.190, 0.200, 2.2, 2.6),
    Section(-2.10, 0.310, 0.110, 0.130, 0.115, 2.2, 2.4),
    Section(-2.52, 0.330, 0.060, 0.070, 0.070, 2.2, 2.2),
]

# Airbox and engine cover: a tall narrow spine that widens towards its foot
COVER = [
    Section(-0.33, 0.700, 0.245, 0.200, 0.135, 2.6, 2.4),
    Section(-0.42, 0.680, 0.278, 0.220, 0.160, 2.3, 2.4),
    Section(-0.62, 0.620, 0.330, 0.240, 0.205, 1.9, 2.4),
    Section(-0.95, 0.540, 0.372, 0.240, 0.250, 1.60, 2.4),
    Section(-1.35, 0.460, 0.365, 0.200, 0.235, 1.45, 2.4),
    Section(-1.75, 0.395, 0.310, 0.170, 0.175, 1.40, 2.4),
    Section(-2.10, 0.360, 0.225, 0.150, 0.115, 1.50, 2.4),
    Section(-2.38, 0.350, 0.120, 0.110, 0.075, 1.90, 2.4),
]

# One sidepod: a deep undercut at the front, then a long ramp down to the floor
SIDEPOD = [
    Section(0.42, 0.500, 0.105, 0.120, 0.215, 3.6, 3.0, 0.020, 0.520),
    Section(0.34, 0.498, 0.122, 0.150, 0.236, 3.6, 2.8, 0.032, 0.520),
    Section(0.12, 0.482, 0.146, 0.205, 0.262, 3.4, 2.5, 0.050, 0.500),
    Section(-0.25, 0.445, 0.165, 0.285, 0.285, 3.0, 2.4, 0.050, 0.468),
    Section(-0.62, 0.390, 0.180, 0.290, 0.290, 2.7, 2.4, 0.035, 0.420),
    Section(-1.00, 0.322, 0.175, 0.240, 0.265, 2.5, 2.4, 0.018, 0.350),
    Section(-1.38, 0.255, 0.150, 0.175, 0.205, 2.4, 2.4, 0.006, 0.255),
    Section(-1.72, 0.215, 0.105, 0.130, 0.130, 2.3, 2.3, 0.0, 0.170),
    Section(-1.98, 0.200, 0.060, 0.090, 0.070, 2.2, 2.2, 0.0, 0.110),
]


def intake(ring, depth, lip=0.013):
    """A rounded lip around the front `ring` of a body, and the dark duct behind it."""
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    z = ring[0][2]
    width = max(p[0] for p in ring) - cx

    def inset(by, dz):
        k = 1 - by / width
        height = max(p[1] for p in ring) - cy
        ky = 1 - by / height
        return [(cx + (x - cx) * k, cy + (y - cy) * ky, z + dz) for x, y, _ in ring]

    lips = loft([ring, inset(lip * 0.35, lip * 0.75), inset(lip, lip), inset(lip * 1.75, lip * 0.6), inset(lip * 2.0, -lip)], caps=(False, False))
    duct = loft([inset(lip * 2.0, -lip), inset(lip * 2.6, -depth * 0.4), inset(lip * 5, -depth)], caps=(False, True))
    return lips, duct


def add_tub(model: Model) -> None:
    model.add("chassis__paint@tub", body(TUB, 4, 40))
    # Step on the nose for the aerials, and the camera pods either side of it
    model.add("chassis__dark", ellipsoid((0, 0.512, 1.72), (0.010, 0.035, 0.035), 6, 10))
    model.add_both_sides("chassis__carbon", ellipsoid((0.195, 0.400, 2.00), (0.034, 0.018, 0.075), 8, 14))


def add_sidepods(model: Model) -> None:
    pod = body(SIDEPOD, 4, 36, caps=(False, True))
    lips, duct = intake(SIDEPOD[0].ring(36), 0.30)
    model.add_both_sides("chassis__paint@pod", pod, lips)
    model.add_both_sides("chassis__dark", duct)
    # Cooling louvres in two rows, following the top of the ramp
    for i in range(8):
        z = -0.40 - i * 0.082
        inner, outer = 0.330 - i * 0.004, 0.485 - i * 0.017
        ends = [top_of(pod, x, z + dz) for x, dz in ((inner, 0), (outer, 0.022), (outer, -0.006), (inner, -0.030))]
        model.add_both_sides("chassis__dark", loft([[(x, y + h, zz) for x, y, zz in ends] for h in (-0.012, 0.0025)]))


def add_engine_cover(model: Model) -> None:
    model.add("chassis__paint@cover", body(COVER, 5, 40, caps=(False, True)))
    lips, duct = intake(COVER[0].ring(40)[:20] + [(x, max(y, 0.715), z) for x, y, z in COVER[0].ring(40)[20:]], 0.28)
    model.add("chassis__paint@cover", lips)
    model.add("chassis__dark", duct)
    fin = [(-0.98, 0.880), (-1.10, 0.905), (-1.95, 0.845), (-2.10, 0.800), (-2.16, 0.560), (-1.90, 0.60), (-1.35, 0.80)]
    model.add("chassis__trim", outline_plate(fin, 0, 0.012))
    # Broadcast camera on top of the airbox
    model.add("chassis__accent", box((0, 0.983, -0.50), (0.150, 0.020, 0.055)))
    model.add("chassis__dark", box((0, 0.965, -0.505), (0.034, 0.030, 0.060)))
    # Exhaust, with the wastegate pipes either side of it
    tail = [(0, 0.455, -2.05), (0, 0.475, -2.25), (0, 0.490, -2.47)]
    model.add("chassis__rim", pipe(tail, 0.060))
    model.add_both_sides("chassis__rim", pipe([(0.072, 0.430, -2.10), (0.078, 0.445, -2.28), (0.080, 0.455, -2.42)], 0.021, 10))


def pipe(path, radius, sides=18):
    """An open pipe pointing backwards: the outside, a rounded edge and the inside."""
    (_, _, _), (x1, y1, z1), (x2, y2, z2) = path
    stations = [(*point, radius) for point in path] + [(x2, y2, z2 - 0.004, radius * 0.95), (x2, y2, z2, radius * 0.88), (x1, y1, z1, radius * 0.8)]
    return loft([[(x + r * math.cos(a), y + r * math.sin(a), z) for a in (math.tau * k / sides for k in range(sides))] for x, y, z, r in stations])


def add_cockpit(model: Model) -> None:
    # Opening with a raised headrest around it
    rim = [Section(0.42, 0.628, 0.018, 0.03, 0.15, 2.6), Section(0.30, 0.632, 0.028, 0.03, 0.225, 3.2), Section(-0.05, 0.640, 0.040, 0.03, 0.262, 3.4), Section(-0.34, 0.660, 0.060, 0.03, 0.235, 3.0)]
    model.add("chassis__trim", body(rim, 4, 32))
    model.add("chassis__dark", ellipsoid((0, 0.662, 0.10), (0.205, 0.036, 0.275), 10, 28))
    model.add_both_sides("chassis__dark", body([Section(0.10, 0.690, 0.03, 0.04, 0.025, x=0.205), Section(-0.10, 0.705, 0.045, 0.05, 0.036, x=0.200), Section(-0.33, 0.720, 0.06, 0.06, 0.045, x=0.170)], 4, 16))
    # Driver: helmet, visor and shoulders
    model.add("chassis__helmet", ellipsoid((0, 0.775, -0.07), (0.122, 0.135, 0.150), 12, 22))
    model.add("chassis__visor", visor((0, 0.785, -0.07), (0.1245, 0.1375, 0.1525)))
    model.add("chassis__dark", ellipsoid((0, 0.655, -0.05), (0.19, 0.045, 0.11)))
    model.add("chassis__dark", box((0, 0.675, 0.27), (0.24, 0.05, 0.03)))


def visor(centre, radii):
    rows = []
    for r in range(6):
        pitch = -0.20 + 0.52 * r / 5
        rows.append([
            (centre[0] + radii[0] * math.cos(pitch) * math.sin(a), centre[1] + radii[1] * math.sin(pitch), centre[2] + radii[2] * math.cos(pitch) * math.cos(a))
            for a in (-1.45 + 2.9 * k / 18 for k in range(19))
        ])
    return loft([list(reversed(row)) for row in rows], caps=(False, False), closed=False)


def add_halo(model: Model) -> None:
    half = [(0.0, 0.905, 0.435), (0.085, 0.908, 0.405), (0.165, 0.910, 0.30), (0.222, 0.908, 0.13), (0.245, 0.895, -0.08), (0.238, 0.862, -0.28), (0.205, 0.800, -0.43), (0.185, 0.730, -0.50)]
    path = blend([*reversed([(-x, y, z) for x, y, z in half[1:]]), *half], 3)
    model.add("chassis__carbon", tube(path, 0.029, 10, 0.72))
    pillar = blend([(0, 0.905, 0.43), (0, 0.845, 0.50), (0, 0.735, 0.60), (0, 0.610, 0.70)], 4)
    model.add("chassis__carbon", tube(pillar, [0.020 + 0.012 * i / (len(pillar) - 1) for i in range(len(pillar))], 12, 1.5))


def add_mirrors(model: Model) -> None:
    shell = body([Section(0.505, 0.705, 0.020, 0.020, 0.055, 3, 3, 0, 0.555), Section(0.475, 0.705, 0.034, 0.034, 0.090, 3.4, 3.4, 0, 0.555), Section(0.395, 0.705, 0.036, 0.036, 0.094, 3.6, 3.6, 0, 0.555)], 4, 24)
    model.add_both_sides("chassis__paint", shell)
    model.add_both_sides("chassis__visor", box((0.555, 0.705, 0.394), (0.165, 0.055, 0.004)))
    stay = tube([(0.335, 0.60, 0.46), (0.42, 0.665, 0.455), (0.50, 0.700, 0.45)], 0.010, 8, 2.2)
    outer = tube([(0.60, 0.60, 0.33), (0.61, 0.65, 0.40), (0.60, 0.69, 0.43)], 0.008, 8, 2.0)
    model.add_both_sides("chassis__carbon", stay, outer)


def add_bodywork(model: Model) -> None:
    add_tub(model)
    add_sidepods(model)
    add_engine_cover(model)
    add_cockpit(model)
    add_halo(model)
    add_mirrors(model)
