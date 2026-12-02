"""Builds detail-twin details for the app: a registry of details, their editable specs,
one build that returns the viewer payload, checks, STEP and IFC bytes."""
from __future__ import annotations

import copy
import importlib
import json
import tempfile
import threading
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent
_LOCK = threading.Lock()   # case modules read module-level SPEC dicts: one build at a time


@dataclass
class Detail:
    key: str
    label: str
    module: str
    group: str                   # 'Pole arm connections' | 'detail-twin samples'
    spec_attr: str = "SPEC"      # module-level dict edited by the app; '' = module constants
    consts: tuple = ()           # module-level scalars edited when spec_attr == ''
    base: dict | None = None     # starting values (pole details: one SPEC module, two presets)
    fixed: dict = field(default_factory=dict)   # keys the user does not edit
    help: dict = field(default_factory=dict)
    labels: dict = field(default_factory=dict)
    hidden: tuple = ()            # keys not shown (carried at their sample value)
    blurb: str = ""


def _pole(key, label, preset, bracket):
    m = importlib.import_module("pole.connection_case")
    hidden = m.THREE_ONLY if bracket == "Bent" else m.BENT_ONLY
    return Detail(key, label, "pole.connection_case", "Pole arm connections",
                  base=copy.deepcopy(getattr(m, preset)), fixed={"bracket": bracket}, help=m.HELP,
                  labels=m.LABELS, hidden=hidden,
                  blurb="Thru-vangs through a 12-sided tapered pole, bracket, arm shaft and bolts. "
                        "Width chain per the Arm Connection Design Mathcad sheets; fit measured on the solids.")


def registry() -> list[Detail]:
    return [
        _pole("bent", "Bent bracket", "SPEC_BENT", "Bent"),
        _pole("three_piece", "3-piece bracket", "SPEC_3PC", "3-piece"),
        Detail("shear_tab", "Beam to column shear tab", "cases.steel_shear_tab", "detail-twin samples",
               blurb="Single-plate shear connection: tab, welds, bolts, washers, nuts."),
        Detail("beam_girder_cope", "Coped beam to girder", "cases.beam_girder_cope", "detail-twin samples",
               blurb="Coped beam with a single-plate connection to the girder web."),
        Detail("footing", "Column base: footing and pedestal", "cases.footing_pedestal", "detail-twin samples",
               blurb="Spread footing, pedestal, bar cage, anchor rods, grout and base plate."),
        Detail("holddown", "Wood shear wall hold-down", "cases.wood_holddown", "detail-twin samples",
               blurb="Shear wall end with a hold-down, sill anchors and sheathing nails."),
        Detail("portal", "One-bay frame (bent)", "cases.portal_bent", "detail-twin samples", spec_attr="",
               consts=("SPAN", "COL_LEN"),
               blurb="Two columns on footings with a beam on shear tabs. Span and column length editable."),
    ]


def default_spec(d: Detail) -> dict:
    if d.base is not None:
        return {k: v for k, v in d.base.items() if k not in d.fixed}
    m = importlib.import_module(d.module)
    if d.spec_attr:
        return copy.deepcopy(getattr(m, d.spec_attr))
    return {c: getattr(m, c) for c in d.consts}


def _build(d: Detail, spec: dict):
    m = importlib.import_module(d.module)
    if d.base is not None:
        return m.build(dict(d.base, **spec, **d.fixed))
    if d.spec_attr:
        target = getattr(m, d.spec_attr)
        saved = copy.deepcopy(target)
        try:
            target.clear()
            target.update(spec)
            return m.build()
        finally:
            target.clear()
            target.update(saved)
    saved = {c: getattr(m, c) for c in d.consts}
    try:
        for c, v in spec.items():
            setattr(m, c, v)
        return m.build()
    finally:
        for c, v in saved.items():
            setattr(m, c, v)


def build(d: Detail, spec: dict) -> dict:
    """Build one detail. Returns payload (viewer), checks, bom, notes, STEP and IFC bytes."""
    with _LOCK:
        a = _build(d, spec)
        fid = a.mesh_fidelity()
        a.check("Display mesh volume against exact solid volume, worst part", f"{fid * 100:.3f}% off",
                "under 0.5%", fid < 0.005)
        payload = a.payload()
        with tempfile.TemporaryDirectory() as td:
            sp, ip = Path(td) / f"{a.id}.step", Path(td) / f"{a.id}.ifc"
            a.to_step(sp)
            ifc_err = ""
            try:
                a.to_ifc(ip)
                ifc = ip.read_bytes()
            except Exception as e:          # ifcopenshell missing or failed: STEP still delivered
                ifc, ifc_err = None, str(e)
            step = sp.read_bytes()
    weight = sum((it.weight or 0.0) for it in a.items)
    return dict(id=a.id, title=a.title, blurb=a.blurb, payload=payload, checks=list(a.checks),
                notes=list(a.notes), bom=payload.get("bom", []), stats=payload.get("stats", {}),
                step=step, ifc=ifc, ifc_err=ifc_err, weight=weight, n_parts=len(a.items))


_CDN = "https://cdn.jsdelivr.net/npm/three@0.147.0/"
_VENDOR = {"build/three.min.js": "three.min.js",
           "examples/js/controls/OrbitControls.js": "OrbitControls.js",
           "examples/js/environments/RoomEnvironment.js": "RoomEnvironment.js"}


def inline_three(page: str) -> str:
    """Replace the three.js CDN script tags with the vendored files (viewer/vendor, three.js
    r147, MIT), so the 3D view works where the CDN is blocked."""
    for src, fn in _VENDOR.items():
        tag = f'<script src="{_CDN}{src}"></script>'
        js = (ROOT / "viewer" / "vendor" / fn).read_text(encoding="utf-8")
        page = page.replace(tag, f"<script>{js}</script>")
    return page


def sample_sheet_html() -> str:
    return inline_three((ROOT / "viewer" / "sample_sheet.html").read_text(encoding="utf-8"))


def viewer_html(payloads: list[dict], css_override: str = "", theme: str = "dark", short: str = "") -> str:
    """The detail-twin viewer page (viewer/template.html) with the payloads injected."""
    cases = []
    for p in payloads:
        c = dict(p)
        c["short"] = short or c.get("title", "")
        cases.append(c)
    data = json.dumps(cases, separators=(",", ":")).replace("</", "<\\/")
    body = (ROOT / "viewer" / "template.html").read_text(encoding="utf-8").replace("/*__DATA__*/", data)
    body = inline_three(body).replace("to-scale structural details, sample set", "to-scale structural detail")
    return (f'<!doctype html><html data-theme="{theme}"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<link href="https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700&family=Roboto+Mono:'
            'wght@400;500&display=swap" rel="stylesheet">'
            '<style>body{margin:0}[hidden]{display:none!important}img{max-width:100%}</style></head><body>'
            + body + f"<style>{css_override}</style></body></html>")
