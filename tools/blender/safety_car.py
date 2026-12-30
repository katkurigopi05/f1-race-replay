"""The safety car: a low two-door coupe with a light bar on its roof."""

import math

from shapes import Model, Section, body, box, lathe, loft, mirrored, moved, side_of, top_of, tube
from wheels import tyre_profile

WHEEL_RADIUS = 0.345
AXLES = (1.42, -1.32)

# Lower body from the nose to the tail: z, widest height, up, down, half width, corners
BODY = [
    Section(2.36, 0.430, 0.090, 0.240, 0.600, 2.8, 4.0),
    Section(2.28, 0.450, 0.150, 0.290, 0.780, 3.2, 4.4),
    Section(2.02, 0.490, 0.200, 0.345, 0.915, 3.8, 5.0),
    Section(1.42, 0.555, 0.250, 0.420, 0.978, 4.4, 5.6),
    Section(0.80, 0.580, 0.262, 0.445, 0.945, 4.6, 5.6),
    Section(0.10, 0.590, 0.275, 0.455, 0.930, 4.6, 5.6),
    Section(-0.60, 0.605, 0.290, 0.470, 0.945, 4.4, 5.6),
    Section(-1.32, 0.640, 0.300, 0.490, 0.990, 4.0, 5.6),
    Section(-1.90, 0.655, 0.275, 0.440, 0.940, 3.8, 5.0),
    Section(-2.18, 0.650, 0.235, 0.380, 0.860, 3.8, 4.6),
    Section(-2.27, 0.640, 0.200, 0.330, 0.800, 3.8, 4.4),
]

# Cabin: windscreen, roof and the long rear window
CABIN = [
    Section(0.86, 0.790, 0.030, 0.10, 0.660, 3.4, 3.0),
    Section(0.56, 0.830, 0.155, 0.14, 0.735, 3.4, 3.0),
    Section(0.14, 0.870, 0.315, 0.16, 0.735, 3.2, 3.0),
    Section(-0.28, 0.880, 0.358, 0.16, 0.715, 3.2, 3.0),
    Section(-0.75, 0.880, 0.328, 0.16, 0.690, 3.0, 3.0),
    Section(-1.30, 0.870, 0.205, 0.14, 0.625, 2.9, 3.0),
    Section(-1.86, 0.860, 0.050, 0.10, 0.540, 2.8, 3.0),
]


def arch(z):
    return moved(lathe([(0.60, 0.0), (0.60, 0.405), (1.10, 0.405), (1.10, 0.0)], 36), 0, WHEEL_RADIUS + 0.012, z)


WHEEL_ARCHES = {"body": [mesh for z in AXLES for mesh in (arch(z), mirrored(arch(z)))]}


def add_lights(model: Model) -> None:
    model.add_both_sides("safety__lamp", body([Section(2.235, 0.540, 0.040, 0.035, 0.060, 3, 3, 0.01, 0.655), Section(2.02, 0.600, 0.055, 0.040, 0.105, 3, 3, 0.02, 0.765), Section(1.90, 0.635, 0.030, 0.030, 0.070, 3, 3, 0.02, 0.805)], 3, 16))
    model.add_both_sides("safety__brake", box((0.525, 0.725, -2.272), (0.36, 0.045, 0.020)), box((0.735, 0.725, -2.225), (0.115, 0.045, 0.070)))
    # Light bar
    model.add("safety__dark", body([Section(-0.12, 1.262, 0.022, 0.030, 0.47, 4, 4), Section(-0.22, 1.266, 0.030, 0.034, 0.50, 4, 4), Section(-0.36, 1.262, 0.022, 0.030, 0.48, 4, 4)], 3, 20))
    model.add_both_sides("safety__beacon", box((0.315, 1.292, -0.235), (0.30, 0.040, 0.150)))
    model.add("safety__beacon", box((0, 1.290, -0.235), (0.18, 0.036, 0.135)))


def add_details(model: Model) -> None:
    grille = body([Section(2.372, 0.355, 0.075, 0.075, 0.47, 3.4, 3.4), Section(2.25, 0.355, 0.085, 0.085, 0.50, 3.4, 3.4)], 1, 28)
    model.add("safety__dark", grille)
    model.add_both_sides("safety__dark", box((0.655, 0.345, 2.285), (0.15, 0.11, 0.10)))
    model.add("safety__trim", loft([[(x, 0.155, z), (x, 0.185, z)] + [(x, 0.186, z - 0.04), (x, 0.150, z - 0.04)] for x, z in ((-0.80, 2.16), (-0.55, 2.34), (0, 2.42), (0.55, 2.34), (0.80, 2.16))]))
    # Diffuser, exhausts and boot spoiler
    model.add("safety__dark", box((0, 0.315, -2.215), (1.30, 0.22, 0.12)))
    for x in (0.44, 0.58):
        model.add_both_sides("safety__rim", moved(tail_pipe(0.045), x, 0.335, -2.25))
    model.add("safety__trim", body([Section(-2.00, 0.918, 0.010, 0.04, 0.72, 3, 3), Section(-2.18, 0.935, 0.012, 0.05, 0.74, 3, 3), Section(-2.29, 0.962, 0.007, 0.012, 0.73, 3, 3)], 2, 24))
    # Door mirrors
    model.add_both_sides("safety__paint", body([Section(0.60, 0.905, 0.025, 0.025, 0.060, 3, 3, 0, 0.985), Section(0.54, 0.905, 0.050, 0.045, 0.098, 3.4, 3.4, 0, 0.990), Section(0.46, 0.905, 0.052, 0.047, 0.102, 3.6, 3.6, 0, 0.990)], 2, 18))
    model.add_both_sides("safety__dark", box((0.86, 0.872, 0.52), (0.16, 0.018, 0.04)))
    # Bonnet vents
    shell = body(BODY, 5, 40)
    for x in (0.30, 0.38):
        corners = [top_of(shell, x + dx, z) for dx, z in ((0, 1.18), (0.045, 1.18), (0.045, 0.98), (0, 0.98))]
        model.add_both_sides("safety__dark", loft([[(px, py + h, pz) for px, py, pz in corners] for h in (-0.02, 0.002)]))


def add_doors(model: Model) -> None:
    """Seams around the doors, half sunk into the bodywork, and their handles."""
    shell = body(BODY, 5, 40)
    # The upright seams run between two rings of the body's points: a point inside a seam would be baked black
    corners = [(0.70, 0.82), (0.74, 0.62), (0.75, 0.42), (0.69, 0.345), (-0.56, 0.345), (-0.64, 0.42), (-0.67, 0.62), (-0.715, 0.82)]
    path = [(z0 + (z1 - z0) * k / 12, y0 + (y1 - y0) * k / 12) for (z0, y0), (z1, y1) in zip(corners, corners[1:]) for k in range(12)]
    points = [side_of(shell, y, z) for z, y in [*path, corners[-1]]]
    model.add_both_sides("safety__dark", tube([(x + 0.0015, y, z) for x, y, z in points], 0.0045, 6))
    x, y, z = side_of(shell, 0.715, -0.50)
    model.add_both_sides("safety__trim", box((x + 0.004, y, z), (0.022, 0.024, 0.17)))


def tail_pipe(radius):
    stations = [(0.06, radius), (-0.03, radius), (-0.034, radius * 0.92), (-0.03, radius * 0.85), (0.05, radius * 0.8)]
    return loft([[(r * math.cos(a), r * math.sin(a), z) for a in (math.tau * k / 14 for k in range(14))] for z, r in stations])


def add_wheel(model: Model) -> None:
    outer, inner, rim = 0.125, -0.145, 0.262
    model.add("safetyWheel__rubber", lathe(tyre_profile(outer, inner, WHEEL_RADIUS, rim, 0.022), 40))
    model.add("safetyWheel__rim", lathe([(outer - 0.05, rim - 0.004), (outer - 0.012, rim + 0.004), (outer - 0.008, rim - 0.006), (outer - 0.05, rim - 0.020)], 40))
    model.add("safetyWheel__dark", lathe([(outer - 0.05, rim), (outer - 0.10, rim - 0.01), (outer - 0.10, 0.0)], 32))
    model.add("safetyWheel__rim", lathe([(outer - 0.03, 0.055), (outer - 0.020, 0.050), (outer - 0.018, 0.0)], 16))
    for k in range(10):
        a = math.tau * (k // 2) / 5 + (0.17 if k % 2 else -0.17)
        c, s = math.cos(a), math.sin(a)
        rings = [[(x, r * c - w * s, r * s + w * c) for x, w in ((face, -half), (face, half), (face - 0.035, half), (face - 0.035, -half))] for r, face, half in ((0.03, outer - 0.022, 0.018), (0.14, outer - 0.026, 0.015), (rim - 0.008, outer - 0.014, 0.017))]
        model.add("safetyWheel__rim", loft(rings))


def safety_car() -> Model:
    model = Model()
    model.add("safety__paint@body", body(BODY, 5, 40))
    model.add("safety__glass@cabin", body(CABIN, 5, 36))
    add_lights(model)
    add_details(model)
    add_doors(model)
    add_wheel(model)
    return model
