"""Wheels for the F1 car and the safety car. The outer face looks towards +X."""

import math

from shapes import Model, box, lathe, loft, moved, sheet


def tyre_profile(outer, inner, radius, rim, shoulder):
    """(x, radius) from the inner bead over the tread to the outer bead, x across the tyre."""
    side = radius - shoulder
    out = [(inner + 0.022, rim)]
    out += [(inner + 0.004, rim + (side - rim) * 0.45), (inner, rim + (side - rim) * 0.8)]
    out += [(inner + shoulder * (1 - math.cos(a)), side + shoulder * math.sin(a)) for a in (math.pi / 2 * k / 4 for k in range(5))]
    out += [((inner + outer) / 2, radius + 0.002)]
    out += [(outer - shoulder * (1 - math.cos(a)), side + shoulder * math.sin(a)) for a in (math.pi / 2 * k / 4 for k in reversed(range(5)))]
    out += [(outer, rim + (side - rim) * 0.8), (outer - 0.004, rim + (side - rim) * 0.45), (outer - 0.022, rim)]
    return out


def sidewall_marks(outer, rim, radius):
    """The compound colour on the sidewall: two long marks and two short ones, just off the rubber."""
    low, high = rim + (radius - rim) * 0.40, rim + (radius - rim) * 0.62
    profile = [(outer - 0.003, low), (outer + 0.0025, low + 0.002), (outer + 0.0035, (low + high) / 2), (outer + 0.0030, high - 0.002), (outer - 0.004, high)]
    out = []
    for middle, half in ((0.0, 0.92), (math.pi, 0.92), (math.pi / 2, 0.20), (3 * math.pi / 2, 0.20)):
        out.append(lathe(profile, max(4, int(half * 18)), middle - half, half * 2))
    return out


def wheel_cover(outer, rim):
    """The closed disc over an 18-inch wheel: a shallow cone with raised ribs and a centre nut."""
    face = outer - 0.018
    parts = {
        "rim": [
            lathe([(face - 0.03, rim - 0.004), (face + 0.004, rim + 0.004), (face + 0.010, rim - 0.004), (face + 0.004, rim - 0.018), (face - 0.004, rim - 0.022)], 36),
            lathe([(face - 0.01, 0.052), (face + 0.012, 0.050), (face + 0.016, 0.040), (face + 0.004, 0.034), (face + 0.004, 0.0)], 20),
        ],
        "cover": [lathe([(face - 0.004, rim - 0.021), (face + 0.001, rim - 0.045), (face - 0.010, rim * 0.62), (face - 0.022, 0.062), (face - 0.012, 0.050)], 36)],
    }
    for k in range(10):
        a = math.tau * k / 10
        c, s = math.cos(a), math.sin(a)
        rib = [
            [(x, r * c - w * s, r * s + w * c) for x, w in ((depth + 0.005, -half), (depth + 0.005, half), (depth - 0.004, half), (depth - 0.004, -half))]
            for r, depth, half in ((0.064, face - 0.020, 0.0045), (rim * 0.62, face - 0.009, 0.0065), (rim - 0.046, face + 0.001, 0.0085))
        ]
        parts["rim"].append(loft(rib))
    return parts


def add_f1_wheel(model: Model, node: str, radius: float, width: float, inset: float) -> None:
    """`inset` moves the wheel inwards from its suspension point, so the car is 2 m wide."""
    outer, inner, rim = width / 2 - inset, -width / 2 - inset, 0.236
    model.add(f"{node}__rubber", lathe(tyre_profile(outer, inner, radius, rim, 0.030), 40))
    model.add(f"{node}__band", *sidewall_marks(outer, rim, radius))
    for material, meshes in wheel_cover(outer, rim).items():
        model.add(f"{node}__{material}", *meshes)
    # Inside: rim barrel and the closed back
    model.add(f"{node}__dark", lathe([(inner + 0.03, rim), (inner + 0.05, rim - 0.012), (inner + 0.05, 0.0)], 32))


def add_brake_duct(model: Model, node: str, radius: float, width: float, inset: float) -> None:
    """The drum behind the wheel and the vane over the tyre. They steer but do not spin."""
    inner = -width / 2 - inset
    model.add(f"{node}__carbon", lathe([(inner - 0.065, 0.0), (inner - 0.065, 0.135), (inner - 0.05, 0.150), (inner + 0.05, 0.155)], 28))
    rows = []
    for k in range(13):
        a = math.radians(-46 + 92 * k / 12)
        reach = 0.11 * math.cos(a * 1.7) + 0.03
        r = radius + 0.030
        rows.append([(inner - 0.020 + reach * share, (r + 0.012 * share) * math.cos(a), (r + 0.012 * share) * math.sin(a)) for share in (0, 0.33, 0.66, 1)])
    model.add(f"{node}__carbon", sheet(rows, 0.007))
    model.add(f"{node}__carbon", moved(box((0, 0, 0), (0.008, 0.22, 0.10)), inner - 0.018, radius - 0.085, 0))


def add_f1_wheels(model: Model) -> None:
    add_f1_wheel(model, "wheelFront", 0.350, 0.305, 0.040)
    add_f1_wheel(model, "wheelRear", 0.360, 0.405, 0.105)
    add_brake_duct(model, "ductFront", 0.350, 0.305, 0.040)
