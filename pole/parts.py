"""Canonical solids for transmission-pole arm connections, in the detail-twin conventions
(inches, built once in a local frame, placed with core.frame)."""
from __future__ import annotations

import math
from functools import lru_cache

from build123d import Plane, Pos, Rectangle, RegularPolygon, extrude, fillet, loft


def _poly(apothem: float, sides: int, flat_on_x: bool = True):
    """Regular polygon on local XY with the given apothem (half the across-flats width).
    flat_on_x: a flat faces +X (and, for 4/8/12 sides, +Y too)."""
    p = RegularPolygon(apothem, sides, major_radius=False)
    bb = p.bounding_box()
    if flat_on_x and abs(bb.max.X - apothem) > 1e-6:
        p = p.rotate(_z(), 180.0 / sides)
    elif not flat_on_x and abs(bb.max.X - apothem) < 1e-6:
        p = p.rotate(_z(), 180.0 / sides)
    return p


def _z():
    from build123d import Axis
    return Axis.Z


@lru_cache(maxsize=None)
def poly_shaft(sides: int, af_bot: float, af_top: float, t: float, length: float, flat_on_x: bool = True):
    """Hollow tapered polygonal shaft (pole or arm). Axis on local Z from 0 (across flats
    af_bot) to `length` (af_top). Wall t normal to the flats. flat_on_x: a flat faces +X
    (and +Y for 4/8/12 sides); otherwise a corner does."""
    f = flat_on_x
    out = loft([_poly(af_bot / 2, sides, f), Plane.XY.offset(length) * _poly(af_top / 2, sides, f)])
    inn = loft([_poly(af_bot / 2 - t, sides, f), Plane.XY.offset(length) * _poly(af_top / 2 - t, sides, f)])
    return out - inn


@lru_cache(maxsize=None)
def poly_tube(sides: int, af: float, t: float, length: float, flat_on_x: bool = True):
    """Straight polygonal tube (arm shaft shown near its base), length along local +Z from 0."""
    return extrude(_poly(af / 2, sides, flat_on_x) - _poly(af / 2 - t, sides, flat_on_x), length)


@lru_cache(maxsize=None)
def bent_bracket(x0: float, xi: float, wi: float, t: float, r: float, h: float):
    """Bent-plate U bracket in plan on local XY, extruded along +Z by h.
    Legs run along X from x0 to the bend; their inside faces at y = +/- wi/2. The face
    closes the U at x = xi (inside) .. xi + t (outside). Inside bend radius r."""
    xo = xi + t
    outer = Pos((x0 + xo) / 2, 0, 0) * Rectangle(xo - x0, wi + 2 * t)
    outer = fillet([v for v in outer.vertices() if abs(v.X - xo) < 1e-6], r + t)
    inner = Pos((x0 - 1 + xi) / 2, 0, 0) * Rectangle(xi - x0 + 1, wi)
    inner = fillet([v for v in inner.vertices() if abs(v.X - xi) < 1e-6], r)
    return extrude(outer - inner, h)


def bolt_key(d: float) -> str | None:
    """Catalog key for a bolt diameter ('3/4' for 0.75) when the detail-twin BOLT table has it."""
    from detailtwin.catalog import BOLT
    for k, b in BOLT.items():
        if abs(b["d"] - d) < 1e-6:
            return k
    return None


def sixteenth_up(x: float) -> float:
    return math.ceil(round(x * 16, 6)) / 16.0
