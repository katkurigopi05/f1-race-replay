"""The F1 car's aerodynamics: front wing, floor, diffuser, beam wing and rear wing."""

import math

from shapes import Model, blend, box, curve, loft, outline_plate, sheet, tube, unit, upright, wing

FRONT_WING_TIP = 0.955

# Front wing elements, lowest first: leading edge at the middle and at the tip, chord, angle
FRONT_ELEMENTS = [
    # y in, y out, z in, z out, chord in, chord out, angle in, angle out
    (0.095, 0.075, 2.685, 2.430, 0.215, 0.170, 0.05, 0.10),
    (0.118, 0.108, 2.485, 2.275, 0.155, 0.120, 0.20, 0.24),
    (0.160, 0.150, 2.345, 2.170, 0.140, 0.105, 0.38, 0.42),
    (0.222, 0.205, 2.225, 2.080, 0.125, 0.095, 0.56, 0.60),
]


def front_element(index):
    y_in, y_out, z_in, z_out, chord_in, chord_out, angle_in, angle_out = FRONT_ELEMENTS[index]
    inner = 0.0 if index == 0 else 0.115
    stations = []
    for k in range(7):
        share = k / 6
        x = inner + (FRONT_WING_TIP - inner) * share
        # The middle of each half dips towards the road, and the tips sweep back
        dip = -0.022 * math.sin(math.pi * min(1, share * 1.15)) if index < 2 else 0.018 * math.sin(math.pi * share)
        sweep = share**1.5
        mix = lambda a, b: a + (b - a) * sweep
        stations.append((x, mix(y_in, y_out) + dip, mix(z_in, z_out), mix(chord_in, chord_out), mix(angle_in, angle_out), 0.016, 0.0))
    return wing(stations, 2, 0.07)


def add_front_wing(model: Model) -> None:
    for index, material in enumerate(("carbon", "carbon", "paint", "trim")):
        model.add_both_sides(f"chassis__{material}", front_element(index))
    # Endplate: bows outwards at mid height and rises towards the back
    rows = []
    for k in range(9):
        share = k / 8
        y = 0.045 + 0.285 * share
        front = 2.475 - 0.33 * share**1.7
        back = 2.02 - 0.035 * math.sin(math.pi * share)
        rows.append((0.962 + 0.030 * math.sin(math.pi * min(1, share * 1.1)), y, front, back))
    model.add_both_sides("chassis__paint", upright(rows, 0.010))
    model.add_both_sides("chassis__carbon", box((0.975, 0.047, 2.25), (0.055, 0.008, 0.44)))
    dive = wing([(0.985, 0.165, 2.31, 0.20, 0.38, 0.008, 0), (1.035, 0.172, 2.25, 0.13, 0.42, 0.006, 0)], 2)
    model.add_both_sides("chassis__carbon", dive)
    # Slot brackets that hold the flaps
    for x in (0.34, 0.62):
        bracket = [(2.44, 0.082), (2.46, 0.100), (2.12, 0.285), (2.08, 0.275), (2.20, 0.150)]
        model.add_both_sides("chassis__carbon", outline_plate(bracket, x, 0.006))


FLOOR_EDGE = [(-1.45, 0.545), (-1.20, 0.600), (-0.95, 0.735), (-0.60, 0.790), (0.10, 0.800), (0.62, 0.775), (0.98, 0.640)]


def floor_height(x, z):
    """The floor lies low, rises into the tunnel mouths at the front and curls up at its edge."""
    mouth = curve([(0.30, 0.0), (1.00, 1.0)], z) * curve([(0.10, 0.25), (0.30, 1.0), (0.62, 0.92), (0.80, 0.35)], abs(x))
    edge = curve(FLOOR_EDGE, z)
    curl = curve([(edge - 0.09, 0.0), (edge, 1.0)], abs(x)) * curve([(-1.40, 1.0), (0.35, 0.8), (0.70, 0.0)], z)
    return 0.072 + 0.185 * mouth + 0.030 * curl


def add_floor(model: Model) -> None:
    rows = []
    for k in range(25):
        z = 0.98 - 2.43 * k / 24
        edge = curve(FLOOR_EDGE, z)
        shares = [math.sin(math.pi / 2 * (-1 + 2 * i / 22)) for i in range(23)]
        rows.append([(edge * s, floor_height(edge * s, z), z) for s in shares])
    model.add("chassis__carbon", sheet(rows, 0.016))
    model.add("chassis__dark", box((0, 0.045, -0.35), (0.30, 0.022, 2.9)))
    # Fences that split the air at the tunnel mouths, turning outwards towards the back
    for x, length, turn in ((0.285, 0.60, 0.00), (0.395, 0.56, 0.05), (0.505, 0.52, 0.09), (0.605, 0.46, 0.11)):
        path = []
        for k in range(8):
            share = k / 7
            z = 1.03 - length * share
            path.append((x + turn * share**2, z))
        rings = [[(px + 0.004, 0.050, z), (px + 0.004, floor_height(px, z) + 0.004, z), (px - 0.004, floor_height(px, z) + 0.004, z), (px - 0.004, 0.050, z)] for px, z in path]
        model.add_both_sides("chassis__carbon", loft(rings))
    # Edge wing: a separate strip outboard of the floor
    strip = blend([(0.812, 0.098, 0.12), (0.828, 0.105, -0.20), (0.818, 0.112, -0.62), (0.765, 0.118, -0.98)], 5)
    model.add_both_sides("chassis__carbon", loft([[(x - 0.024, y, z), (x + 0.020, y + 0.012, z), (x + 0.020, y + 0.018, z), (x - 0.024, y + 0.006, z)] for x, y, z in strip]))


def add_diffuser(model: Model) -> None:
    rows = []
    for k in range(13):
        share = k / 12
        z = -1.42 - 0.92 * share
        half = 0.525 - 0.035 * share
        y = 0.074 + 0.265 * share**1.35
        rows.append([(half * (-1 + 2 * i / 16), y + 0.012 * math.cos(math.pi * i / 8) * share, z) for i in range(17)])
    model.add("chassis__carbon", sheet(rows, 0.014))
    for x in (0.16, 0.33, 0.505):
        plate = [(-1.55, 0.05), (-1.55, 0.09), (-1.95, 0.185), (-2.34, 0.340), (-2.34, 0.075), (-2.00, 0.05)]
        model.add_both_sides("chassis__carbon", outline_plate(plate, x, 0.008))
    # Crash structure with the rain light
    model.add("chassis__carbon", box((0, 0.335, -2.53), (0.105, 0.105, 0.10)))
    model.add("chassis__brake", box((0, 0.335, -2.586), (0.050, 0.085, 0.012)))


def endplate_offset(y):
    """The rear wing's sides lean in towards the floor."""
    return curve([(0.25, 0.405), (0.55, 0.450), (0.78, 0.484)], y)


def add_rear_endplates(model: Model) -> None:
    rows = []
    for k in range(17):
        share = k / 16
        y = 0.215 + 0.725 * share
        front = curve([(0.0, -2.16), (0.45, -2.27), (0.80, -2.045), (0.94, -2.045), (1.0, -2.09)], share)
        back = curve([(0.0, -2.36), (0.55, -2.555), (0.93, -2.625), (1.0, -2.585)], share)
        rows.append((endplate_offset(y), y, front, back))
    split = next(i for i, row in enumerate(rows) if row[1] > 0.56)
    model.add_both_sides("chassis__carbon", upright(rows[: split + 1], 0.011))
    model.add_both_sides("chassis__paint", upright(rows[split:], 0.011))
    # Rain lights down the back edge
    light = [(endplate_offset(y), y, curve([(0.56, -2.553), (0.84, -2.622)], y) + 0.012, curve([(0.56, -2.558), (0.84, -2.627)], y)) for y in (0.60, 0.67, 0.74, 0.81)]
    model.add_both_sides("chassis__brake", upright(light, 0.015))


def add_rear_wing(model: Model) -> None:
    # The main plane bows down in the middle and turns up into the endplates
    main = [(0.0, 0.775, -2.075, 0.300, 0.10, 0.030, 0.0), (0.20, 0.780, -2.075, 0.300, 0.10, 0.030, 0.02), (0.36, 0.800, -2.075, 0.292, 0.12, 0.028, 0.10), (0.445, 0.828, -2.075, 0.280, 0.14, 0.024, 0.50), (0.482, 0.872, -2.078, 0.265, 0.16, 0.018, 1.10)]
    model.add_both_sides("chassis__carbon", wing(main, 3, 0.09))
    for y, z, chord, angle in ((0.395, -2.20, 0.145, 0.22), (0.445, -2.31, 0.115, 0.48)):
        beam = [(0.0, y, z, chord, angle, 0.016, 0.0), (0.26, y + 0.004, z, chord, angle, 0.016, 0.0), (0.430, y + 0.018, z - 0.01, chord * 0.9, angle, 0.012, 0.15)]
        model.add_both_sides("chassis__carbon", wing(beam, 2, 0.09))
    # Swan-neck pylon from the crash structure over to the top of the main plane
    neck = blend([(0.052, 0.36, -2.36), (0.052, 0.55, -2.33), (0.052, 0.72, -2.22), (0.052, 0.825, -2.12), (0.052, 0.842, -2.19), (0.052, 0.812, -2.25)], 5)
    model.add_both_sides("chassis__carbon", swan_neck(neck))
    # Actuator that opens the flap
    model.add("chassis__carbon", tube([(0, 0.795, -2.10), (0, 0.835, -2.16), (0, 0.862, -2.26), (0, 0.852, -2.34)], [0.010, 0.020, 0.020, 0.010], 10, 1.2))
    add_rear_endplates(model)


def swan_neck(path):
    """A thin upright blade that follows `path`: narrow across the car, wide along it."""
    rings = []
    for i, (x, y, z) in enumerate(path):
        before, after = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        _, ty, tz = unit((0, after[1] - before[1], after[2] - before[2]))
        width = 0.034 - 0.018 * i / (len(path) - 1)
        rings.append([(x + sx * 0.006, y + s * width * -tz, z + s * width * ty) for sx, s in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return loft(rings)


def add_drs_flap(model: Model) -> None:
    """The opening flap, modelled around its hinge, flat; the replay sets its angle."""
    flap = [(0.0, -0.004, 0.02, 0.225, 0.02, 0.018, 0.0), (0.30, -0.004, 0.02, 0.225, 0.02, 0.018, 0.0), (0.468, 0.000, 0.02, 0.215, 0.02, 0.016, 0.0)]
    model.add_both_sides("drs__drs", wing(flap, 1, 0.05))
    model.add("drs__carbon", box((0, 0.012, -0.03), (0.022, 0.030, 0.07)))


def add_aerodynamics(model: Model) -> None:
    add_front_wing(model)
    add_floor(model)
    add_diffuser(model)
    add_rear_wing(model)
    add_drs_flap(model)
