"""Arm-to-pole thru-vang connection on a 12-sided tapered pole: bent bracket or 3-piece bracket.

Sizes follow the Arm Connection Design Mathcad sheets (bent v2.0.2, 3-piece v1.0.6) through
pole/arm_connection.py (the same module as the pole optimizer). The solids are then built
and the width fit and fit-up are MEASURED on them, as detail-twin does for its samples.

World frame: pole axis on Z, arm centreline at z = 0 running toward +X, vangs parallel to XZ.
Geometry only: nothing here is designed for load, and welds are not modelled.
"""
from __future__ import annotations

import math

from build123d import Box, Pos

from detailtwin.catalog import BOLT
from detailtwin.core import Assembly, fmt_in, frame, min_distance
from detailtwin.parts import drill, hex_bolt, hex_nut, plate, round_rod
from pole.arm_connection import DEFAULT_CLEARANCE, ArmConnInput, ceil_to, connection_geometry, d_af_min
from pole.parts import bent_bracket, bolt_key, poly_shaft

SRC = "Typed from the Arm Connection Design Mathcad sheet (job inputs), not from a design in this app"

#: 001_3.5ft_SW (bent, v2.0.2): 6 in to 5.5 in 8F arm, 3.5 ft long, 0.625 in Hot-bent bracket.
#: The sheet uses a 2 in vang reduction; the app default is 0 (enter it when the job uses one).
SPEC_BENT = dict(
    bracket="Bent", pole_af=14.1262, pole_t=0.1875, taper=0.25238, seg_len=48.0, sides=12,
    arm_af=6.0, arm_af_tip=5.5, arm_len=42.0, arm_rise=6.0, arm_flats=8, orientation="F-F", arm_t=0.1875,
    t_brkt=0.625, bend="Hot", vang_red=0.0, t_legs=0.0, t_face=0.0,
    d_bolt=0.75, n_bolts=2, sp=4.0, hole=0.8125, clr_vang=3.0, two_sided=False)

#: 3-piece sample of 3PIECE_BRKT v1.0.6: 22 in to 12 in 8F arm, 17 ft long, 1 in legs,
#: 1.75 in face, six 1-1/2 in bolts
SPEC_3PC = dict(
    bracket="3-piece", pole_af=35.8206, pole_t=0.625, taper=0.37241, seg_len=72.0, sides=12,
    arm_af=22.0, arm_af_tip=12.0, arm_len=204.0, arm_rise=12.0, arm_flats=8, orientation="F-F", arm_t=0.375,
    t_brkt=0.0, bend="Hot", vang_red=0.0, t_legs=1.0, t_face=1.75,
    d_bolt=1.5, n_bolts=6, sp=4.0, hole=1.5625, clr_vang=3.0, two_sided=False)

SPEC = dict(SPEC_BENT)

HELP = {
    "bracket": "Bent or 3-piece",
    "pole_af": "Pole across flats at the arm centreline (in)",
    "pole_t": "Pole wall at the arm (in); in a slip-joint lap use both walls + half the lap clearance",
    "taper": "Pole taper (in/ft), drawing only", "seg_len": "Pole length shown (in)",
    "sides": "Pole flats", "arm_af": "Arm across flats at the base, at the bracket face (in)",
    "arm_af_tip": "Arm across flats at the tip (in), drawing only", "arm_flats": "Arm flats",
    "orientation": "F-F or P-P", "arm_t": "Arm wall (in)",
    "arm_len": "Arm length, horizontal, bracket face to tip (in), drawing only",
    "arm_rise": "Arm rise, vertical, arm centreline at the bracket face to the tip (in), drawing only",
    "t_brkt": "Bent bracket plate = vang thickness (in)", "bend": "Hot, Cold or 3T",
    "vang_red": "Bent only: vang width reduction, arm welds on the radius (in)",
    "t_legs": "3-piece legs = vang thickness (in)", "t_face": "3-piece face plate (in)",
    "d_bolt": "Bolt diameter (in)", "n_bolts": "Bolts per vang", "sp": "Bolt spacing (in)",
    "hole": "Bolt hole diameter (in) - input, not checked against a code",
    "clr_vang": "Pole face to first bolt centreline (in), sheet value 3",
    "two_sided": "Vangs through both sides with a second bracket and arm at 180 deg",
}


LABELS = {
    "pole_af": "Pole AF at arm (in)", "pole_t": "Pole wall (in)", "taper": "Taper (in/ft)",
    "seg_len": "Pole shown (in)", "sides": "Pole flats", "arm_af": "Arm AF at base (in)",
    "arm_af_tip": "Arm AF at tip (in)", "arm_len": "Arm length (in)", "arm_rise": "Arm rise (in)",
    "arm_flats": "Arm flats",
    "orientation": "Arm orientation", "arm_t": "Arm wall (in)",
    "t_brkt": "Bracket plate (in)", "bend": "Bend", "vang_red": "Vang reduction (in)",
    "t_legs": "Legs (in)", "t_face": "Face plate (in)", "d_bolt": "Bolt dia (in)", "n_bolts": "Bolts per vang",
    "sp": "Bolt spacing (in)", "hole": "Hole dia (in)",
    "clr_vang": "Pole face to bolt (in)", "two_sided": "Two-sided (vangs through)",
}
BENT_ONLY = ("t_brkt", "bend", "vang_red")
THREE_ONLY = ("t_legs", "t_face")


def _inputs(s) -> ArmConnInput:
    return ArmConnInput(label="arm", from_top=0.0, bracket=s["bracket"], d_arm_af=s["arm_af"],
                        arm_flats=int(s["arm_flats"]), orientation=s["orientation"], t_arm=s["arm_t"],
                        t_brkt=s["t_brkt"], bend=s["bend"], vang_red=s["vang_red"], t_legs=s["t_legs"],
                        t_face=s["t_face"], clearance=s.get("clearance", DEFAULT_CLEARANCE[s["bracket"]]),
                        d_bolt=s["d_bolt"],
                        n_bolts=int(s["n_bolts"]), sp=s["sp"])


def _ident():
    return frame((0, 0, 0), (1, 0, 0), (0, 0, 1))


def build(spec: dict | None = None) -> Assembly:
    s = dict(SPEC if spec is None else spec)
    inp = _inputs(s)
    g = connection_geometry(inp)
    if not g.ok:
        raise ValueError(f"Connection geometry: {g.error}")
    if g.h_vang is None:
        raise ValueError("Bolt diameter, bolts per vang and spacing are needed for the vang height.")
    bent = s["bracket"] == "Bent"
    D, tp, c = s["pole_af"], s["pole_t"], inp.c
    tv, wv, h = g.t_vang, g.w_vang_outer, g.h_vang
    le, l2b = g.L_e, g.L_brkt_2B
    t_face = s["t_brkt"] if bent else s["t_face"]
    h_face = h if bent else g.h_face
    w_face = g.w_brkt_outer if bent else g.w_face

    kind = "bent bracket" if bent else "3-piece bracket"
    a = Assembly(f"arm_conn_{'bent' if bent else '3pc'}", f"Arm connection, {kind}",
                 f"{fmt_in(s['arm_af'])} to {fmt_in(s['arm_af_tip'])} {int(s['arm_flats'])}F arm on a {int(s['sides'])}-sided pole "
                 f"{fmt_in(D)} across flats, thru-vangs {fmt_in(tv)} x {fmt_in(wv)} out-to-out")

    # ---- pole segment, slots cut where the vangs pass -------------------------------
    seg = s["seg_len"]
    af_bot = D + s["taper"] * (seg / 2) / 12.0
    af_top = D - s["taper"] * (seg / 2) / 12.0
    shaft = Pos(0, 0, -seg / 2) * poly_shaft(int(s["sides"]), af_bot, af_top, tp, seg)
    shaft_plain = shaft

    bolt_x = D / 2 + s["clr_vang"]
    if s["two_sided"]:
        L_v = ceil_to(D + 2 * (s["clr_vang"] + le), 0.5)
        xs = -L_v / 2
    else:
        L_v = ceil_to(D + s["clr_vang"] + le + max(tv, 1.0), 0.5)
        xs = bolt_x + le - L_v
    vang_solids = []
    for sgn in (-1, 1):
        y0 = sgn * (wv / 2) - (tv if sgn > 0 else 0.0)
        vang_solids.append((y0, Pos(xs, y0, -h / 2) * Box(L_v, tv, h, align=None)))
    for _, vs in vang_solids:
        shaft = shaft - vs

    a.add("P1", f"Pole, {int(s['sides'])}-sided", "steel", "pole", shaft, _ident(),
          {"Across flats at arm": fmt_in(D), "Wall": fmt_in(tp), "Taper": f"{s['taper']:.5g} in/ft",
           "Length shown": fmt_in(seg)}, SRC, ifc="IfcColumn", steel=True, length=seg)

    # ---- thru-vangs with bolt holes ---------------------------------------------------
    zs = [(i - (int(s["n_bolts"]) - 1) / 2.0) * s["sp"] for i in range(int(s["n_bolts"]))]
    xb_list = [bolt_x] + ([-bolt_x] if s["two_sided"] else [])
    vang = plate(L_v, tv, h)
    for xb in xb_list:
        for z in zs:
            vang = drill(vang, s["hole"], (xb - xs, tv / 2, z + h / 2), axis="Y")
    vangs = []
    for k, (y0, _) in enumerate(vang_solids):
        vangs.append(a.add("V1", "Thru-vang", "plate", "vang", vang, frame((xs, y0, -h / 2), (1, 0, 0), (0, 0, 1)),
                           {"Thickness": fmt_in(tv), "Height": fmt_in(h), "Length": fmt_in(L_v),
                            "Out-to-out": fmt_in(wv)}, SRC, explode=(0, (k * 2 - 1) * 4, 0), ifc="IfcPlate",
                           steel=True))

    # ---- bracket(s), arm(s), bolts ---------------------------------------------------
    sides_list = [(1, bolt_x)] + ([(-1, -bolt_x)] if s["two_sided"] else [])
    brackets, arms, legs_all = [], [], []
    for sgn, xb in sides_list:
        rot_x = (sgn, 0, 0)
        tag = "" if sgn > 0 else "a"
        x0 = abs(xb) - le                     # bracket starts L_e behind the bolt line (L_brkt_2A)
        xi = abs(xb) + l2b                    # inside face of the bracket face
        if bent:
            u = bent_bracket(x0, xi, g.w_brkt_inner, s["t_brkt"], g.rad_brkt, h)
            for z in zs:
                u = drill(u, s["hole"], (abs(xb), 0, z + h / 2), axis="Y")
            br = a.add("B1" + tag, "Bent bracket", "plate", "bracket", u,
                       frame((0, 0, -h / 2), rot_x, (0, 0, 1)),
                       {"Plate": fmt_in(s["t_brkt"]), "Bend radius (inside)": fmt_in(g.rad_brkt),
                        "Bend": s["bend"], "Outside width": fmt_in(g.w_brkt_outer), "Height": fmt_in(h)},
                       SRC, explode=(sgn * 10, 0, 0), ifc="IfcPlate", steel=True)
            brackets.append(br)
            legs_all.append([br])
            x_out = xi + s["t_brkt"]
        else:
            leg = plate(xi - x0, s["t_legs"], h)
            for z in zs:
                leg = drill(leg, s["hole"], (abs(xb) - x0, s["t_legs"] / 2, z + h / 2), axis="Y")
            lg = []
            for k, ysgn in enumerate((-1, 1)):
                y0 = ysgn * (g.w_brkt_inner / 2) - (s["t_legs"] if ysgn < 0 else 0.0)
                lg.append(a.add("B2" + tag, "Bracket leg", "plate", "leg", leg,
                                # local Y maps to world -Y when the frame faces -X
                                frame((sgn * x0, y0 if sgn > 0 else y0 + s["t_legs"], -h / 2), rot_x, (0, 0, 1)),
                                {"Plate": fmt_in(s["t_legs"]), "Height": fmt_in(h), "Length": fmt_in(xi - x0)},
                                SRC, explode=(sgn * 10, ysgn * 4, 0), ifc="IfcPlate", steel=True))
            legs_all.append(lg)
            face = plate(s["t_face"], w_face, h_face)
            br = a.add("B3" + tag, "Bracket face plate", "plate", "face", face,
                       frame((sgn * xi, -sgn * w_face / 2, -h_face / 2), rot_x, (0, 0, 1)),
                       {"Plate": fmt_in(s["t_face"]), "Width": fmt_in(w_face), "Height": fmt_in(h_face)},
                       SRC, explode=(sgn * 14, 0, 0), ifc="IfcPlate", steel=True)
            brackets.append(br)
            x_out = xi + s["t_face"]
        # arm shaft, tapered base -> tip, rising arm_rise over the horizontal arm_len.
        # Built along its own axis from behind the face, then trimmed at the bracket face
        # (the end is cut to sit flat on the vertical face). F-F: a flat faces the vangs (+/-Y).
        if s["arm_af_tip"] > s["arm_af"] + 1e-9 or s["arm_af_tip"] <= 2 * s["arm_t"]:
            raise ValueError("Arm tip across flats must be no larger than the base and more than twice the wall.")
        L_h, rise = s["arm_len"], s["arm_rise"]
        L_ax = math.hypot(L_h, rise)
        th = math.atan2(rise, L_h)
        back = s["arm_af"] * abs(math.tan(th)) + 1.0          # length behind the face, trimmed off
        rate = (s["arm_af"] - s["arm_af_tip"]) / L_ax
        ax = (sgn * math.cos(th), 0.0, math.sin(th))
        org = (sgn * x_out - back * ax[0], 0.0, -back * ax[2])
        tube = poly_shaft(int(s["arm_flats"]), s["arm_af"] + rate * back, s["arm_af_tip"], s["arm_t"],
                          L_ax + back, flat_on_x=(s["orientation"] == "F-F"))
        tube = tube.moved(frame(org, (0, sgn, 0), ax))
        big = L_h + 4 * s["arm_af"] + abs(rise)
        keep = Pos(sgn * (x_out + big / 2), 0, rise / 2) * Box(big, 4 * big, 4 * big)
        tube = tube & keep
        arms.append(a.add("A1" + tag, f"Arm shaft, {int(s['arm_flats'])}F", "steel", "arm" + tag, tube,
                          _ident(),
                          {"Across flats at base": fmt_in(s["arm_af"]), "Across flats at tip": fmt_in(s["arm_af_tip"]),
                           "Wall": fmt_in(s["arm_t"]), "Orientation": s["orientation"],
                           "Length (horizontal)": fmt_in(s["arm_len"]), "Rise": fmt_in(rise),
                           "Slope": f"{math.degrees(th):.2f} deg"},
                          SRC, explode=(sgn * 22, 0, 0), ifc="IfcMember", steel=True, length=s["arm_len"]))
        # bolts through bracket legs and vangs, head on +Y, nut on -Y
        key = bolt_key(s["d_bolt"])
        y_out = g.w_brkt_outer / 2
        if key:
            b = BOLT[key]
            blen = ceil_to(2 * y_out + b["Hn"] + 0.25, 0.25)
            for z in zs:
                a.add("BT1", f"{key} in. heavy hex bolt", "bolt", f"bolt{blen}", hex_bolt(key, blen),
                      frame((xb, y_out, z), (1, 0, 0), (0, 1, 0)),
                      {"Diameter": fmt_in(b["d"]), "Length": fmt_in(blen)}, "detailtwin.catalog BOLT (HAND)",
                      explode=(sgn * 10, 8, 0), ifc="IfcMechanicalFastener")
                a.add("N1", f"{key} in. heavy hex nut", "bolt", "nut", hex_nut(key),
                      frame((xb, -y_out, z), (1, 0, 0), (0, -1, 0)),
                      {"Size": key}, "detailtwin.catalog BOLT (HAND)", explode=(sgn * 10, -8, 0),
                      ifc="IfcMechanicalFastener")
        else:
            blen = 2 * y_out + 2.0 * s["d_bolt"]
            for z in zs:
                a.add("BT1", f"{fmt_in(s['d_bolt'])} bolt (schematic shank)", "bolt", "rod",
                      round_rod(s["d_bolt"], blen),
                      frame((xb, y_out + s["d_bolt"], z), (1, 0, 0), (0, 1, 0)),
                      {"Diameter": fmt_in(s["d_bolt"]),
                       "Note": "size not in the detail-twin bolt table; drawn as a plain shank"},
                      "Schematic", explode=(sgn * 10, 8, 0), ifc="IfcMechanicalFastener")

    # ---- measured checks ----------------------------------------------------------------
    probe = shaft_plain & (Pos(0, 0, 0) * Box(0.02, 4 * D, 0.02))
    pos_y = [p.bounding_box() for p in probe.solids() if p.bounding_box().min.Y > 0]
    y_in = min(bb.min.Y for bb in pos_y)
    y_out_pole = max(bb.max.Y for bb in pos_y)
    v_out = max(v.world.bounding_box().max.Y for v in vangs)
    gap = y_in - v_out
    need = d_af_min(wv, tp, c)
    a.check("Thru-vang width fit: clear gap, vang to pole wall, each side",
            f"{gap:.4f} in. (pole {2 * y_out_pole:.4f} in. AF, needs {need:.4f} in.)",
            f"at least c = {c:g} in.  [AF >= w_vang + 2(t + c)]", gap >= c - 1e-6,
            "Measured on the solids at the arm centreline.")
    fit = min(min_distance(lg.world, v.world) for lgs in legs_all for lg in lgs for v in vangs)
    a.check("Bracket to vang fit-up gap", f"{fit:.4f} in.", "1/16 in. per side (sheets)",
            abs(fit - 1 / 16) < 1e-4)
    for br, arm in zip(brackets, arms):
        fh = br.world.bounding_box().size.Z
        foot = (arm.world & (Pos((1 if arm is arms[0] else -1) * (x_out + 0.01), 0, 0) *
                             Box(0.02, 4 * s["arm_af"], 4 * s["arm_af"]))).bounding_box().size.Z
        a.check("Arm footprint within the bracket face height", f"{foot:.4f} in. on a {fh:.4f} in. face",
                "footprint height at most the face height", foot <= fh + 1e-6,
                "The sloped arm's cut end is taller than its AF by 1/cos(slope).")
        seat = min_distance(br.world, arm.world)
        a.check("Arm seated on the bracket face", f"{seat:.4f} in.", "0", seat < 1e-6)
    # arm width at the bracket face (base), measured on a thin slice of the arm
    xa = x_out if not s["two_sided"] else abs(x_out)
    arm_w = (arms[0].world & (Pos(xa + 0.01, 0, 0) * Box(0.02, 4 * s["arm_af"], 4 * s["arm_af"]))).bounding_box().size.Y
    if bent:
        flat = g.w_brkt_outer - 2 * (g.rad_brkt + s["t_brkt"])
        need_w = arm_w + 2 * s["arm_t"]
        if s["vang_red"] > 0:
            a.check("Arm and its weld on the flat of the bracket face",
                    f"{need_w:.4f} in. on a {flat:.4f} in. flat",
                    "arm + 2 x t_arm within the flat, unless the vang reduction puts the weld on the radius",
                    True, f"Vang reduction {s['vang_red']:g} in.: the weld runs onto the bend radius by design "
                          "(sheet: verify with engineering manager).")
        else:
            a.check("Arm and its weld on the flat of the bracket face", f"{need_w:.4f} in. on a {flat:.4f} in. flat",
                    "arm + 2 x t_arm within the flat", need_w <= flat + 1e-6)
    else:
        a.check("Arm within the bracket face plate", f"{arm_w:.4f} in. arm on a {w_face:.4f} in. face",
                "arm width + 2 x 5/16 in. within the face", arm_w + 2 * 5 / 16 <= w_face + 1e-6)
    top_edge = h / 2 - max(zs)
    a.check("Edge distance, top bolt to top of vang", f"{top_edge:.4f} in.", f"at least L_e = {le:g} in.",
            top_edge >= le - 1e-6, "L_e without the bearing term L_c (needs arm-end forces).")
    if key is None:
        a.check("Bolt size in the bolt table", f"{fmt_in(s['d_bolt'])}", "5/8, 3/4 or 7/8 in. (detail-twin table)",
                True, "Not in the table: the bolts are drawn as plain shanks.")
    tested, clashes = a.interference()
    a.check("Interference between parts", f"{len(clashes)} clashes in {tested} overlapping pairs", "0 clashes",
            not clashes, "; ".join(f"{x.mark}/{y.mark} {v:.4f} in.3" for x, y, v in clashes[:4]))

    # ---- dimensions (measured) ----------------------------------------------------------
    zt = h / 2 + 3.0
    a.dim((bolt_x, -wv / 2, zt), (bolt_x, wv / 2, zt), (0, 0, 2))
    a.dim((0, -y_out_pole, -h / 2 - 3), (0, y_out_pole, -h / 2 - 3), (0, 0, -3))
    a.dim((bolt_x, -g.w_brkt_outer / 2, -h / 2), (bolt_x, g.w_brkt_outer / 2, -h / 2), (6, 0, 0))
    # arm rise: from the arm centreline level at the face to the tip centre, at the tip
    x_tip = x_out + s["arm_len"]
    if abs(s["arm_rise"]) > 1e-6:
        a.dim((x_tip, 0, 0), (x_tip, 0, s["arm_rise"]), (s["arm_af_tip"] / 2 + 4, 0, 0))
    a.dim((x_out, 0, -s["arm_af"] / 2 - 4), (x_tip, 0, -s["arm_af"] / 2 - 4), (0, 0, -3))
    a.notes = [
        "Geometry only. Sizes follow the Arm Connection Design Mathcad sheets; nothing is designed for load.",
        "Welds (vang to pole, arm to bracket, 3-piece legs to face) are not modelled.",
        "Arm length is horizontal (bracket face to tip) and rise is vertical (PLS-POLE davit convention).",
        f"Clearance c = {c:g} in. for a {s['bracket'].lower()} bracket (Mathcad sheet value).",
        f"Width rule: pole AF >= w_vang_outer + 2 (t_pole + c) = {need:.4f} in. against {D:.4f} in.",
    ] + g.notes
    a.view = {"dir": [1.0, -1.3, 0.7], "section": {"axis": "z", "pos": 0.0}}
    return a
