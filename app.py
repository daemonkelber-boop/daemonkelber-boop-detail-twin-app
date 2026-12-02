"""Detail Twin — structural details as exact solids, in the browser.

Built on detail-twin (github.com/dp8l/detail-twin, MIT): every detail is a model of exact
solids; the 3D view, the measured checks, STEP and IFC all come from that one model.
Adds arm-to-pole thru-vang connections (bent and 3-piece brackets) for transmission poles.
"""
from __future__ import annotations

import json

import streamlit as st

import engine
import style_a

st.set_page_config(page_title="Detail Twin", page_icon="📐", layout="wide")
style_a.apply()

DETAILS = engine.registry()
BY_KEY = {d.key: d for d in DETAILS}
CHOICES = {"bracket": ["Bent", "3-piece"], "bend": ["Hot", "Cold", "3T"], "orientation": ["F-F", "P-P"]}


@st.cache_data(show_spinner=False, max_entries=24)
def _build_cached(key: str, spec_json: str) -> dict:
    return engine.build(BY_KEY[key], json.loads(spec_json))


def _frame(page: str, height: int) -> None:
    """Embed a full HTML page (built here from our own template and payload)."""
    if hasattr(st, "iframe"):
        st.iframe(page, height=height)
    else:                                  # Streamlit before st.iframe
        import streamlit.components.v1 as components
        components.html(page, height=height, scrolling=False)


def _spec_key(key):
    return f"spec_{key}"


def _to_json(spec: dict) -> str:
    return json.dumps(spec, sort_keys=True, default=list)


# ---------------------------------------------------------------- sidebar: pick a detail
POLE_KEYS = [d.key for d in DETAILS if d.group == "Pole arm connections"]
SAMPLE_KEYS = [d.key for d in DETAILS if d.group != "Pole arm connections"]
NONE = "—"


def _pick_pole():
    """Choosing a bracket detail closes any sample the user had open."""
    st.session_state["sample"] = NONE


with st.sidebar:
    st.markdown("### Detail Twin")
    st.caption("Exact solids → measured checks, 3D, STEP and IFC")
    pole_sel = st.radio("Arm connection", POLE_KEYS, format_func=lambda k: BY_KEY[k].label, key="pole_detail",
                        on_change=_pick_pole)
    with st.expander("detail-twin samples", expanded=st.session_state.get("sample", NONE) != NONE):
        st.caption("The five sample details of the detail-twin repository, and its published sheet.")
        sample_sel = st.selectbox("Sample", [NONE] + SAMPLE_KEYS + ["sheet"], key="sample",
                                  format_func=lambda k: (k if k == NONE else "Published sample sheet (reference)"
                                                         if k == "sheet" else BY_KEY[k].label))
    st.divider()
    st.toggle("Light mode", key=style_a.MODE_KEY, help="Style A – Dark Engineering: dark is the default; "
              "light uses the system's derived light colours.")

page = "Sample sheet" if sample_sel == "sheet" else "Detail"
sel = sample_sel if sample_sel not in (NONE, "sheet") else pole_sel
d = BY_KEY[sel]
# ---------------------------------------------------------------- sample sheet page
if page == "Sample sheet":
    style_a.header("Detail Twin · reference", "Published detail sheet",
                   "The five detail-twin sample details on a 42 x 30 in. sheet, as published. "
                   "Not rebuilt from edits made in this app.")
    _frame(engine.sample_sheet_html(), 860)
    st.stop()

# ---------------------------------------------------------------- spec editor
style_a.header(f"Detail Twin · {d.group}", d.label, d.blurb)
sk = _spec_key(d.key)
if sk not in st.session_state:
    st.session_state[sk] = engine.default_spec(d)
spec = st.session_state[sk]


def _widget(k, v, col, help_):
    lbl = d.labels.get(k, k)
    if isinstance(v, bool):
        return col.checkbox(lbl, value=v, help=help_)
    if k in CHOICES:
        return col.selectbox(lbl, CHOICES[k], index=CHOICES[k].index(v) if v in CHOICES[k] else 0, help=help_)
    if isinstance(v, int):
        return int(col.number_input(lbl, value=int(v), step=1, help=help_))
    if isinstance(v, float):
        return float(col.number_input(lbl, value=float(v), step=0.0625, format="%.4f", help=help_))
    if isinstance(v, str):
        return col.text_input(lbl, value=v, help=help_)
    txt = col.text_input(lbl, value=json.dumps(v), help=(help_ or "") + " (JSON list)")
    try:
        out = json.loads(txt)
        return tuple(out) if isinstance(v, tuple) else out
    except Exception:
        col.error(f"{k}: not valid JSON")
        return v


with st.container(border=True):
    st.markdown("**Sizes** — every value the detail is built from (inches unless noted)")
    with st.form(f"form_{d.key}"):
        cols = st.columns(4)
        new = {}
        shown = [(k, v) for k, v in spec.items() if k not in d.hidden]
        for i, (k, v) in enumerate(shown):
            new[k] = _widget(k, v, cols[i % 4], d.help.get(k))
        new.update({k: v for k, v in spec.items() if k in d.hidden})
        b1, b2, _ = st.columns([1.2, 1, 4])
        go = b1.form_submit_button("Build detail", type="primary", width="stretch")
        reset = b2.form_submit_button("Reset", width="stretch")
    if reset:
        st.session_state[sk] = engine.default_spec(d)
        st.rerun()
    if go:
        st.session_state[sk] = new
        spec = new

# ---------------------------------------------------------------- build
try:
    with st.spinner("Building exact solids and measuring the checks…"):
        r = _build_cached(d.key, _to_json(spec))
except Exception as e:  # a bad size is reported, not a crash
    st.error(f"Could not build this detail: {e}")
    st.info("Check the sizes above (for example a W shape not in the sample table, a bend not defined for "
            "the plate thickness, or a vang reduction that makes the vangs narrower than the arm).")
    st.stop()

n_ok = sum(c["ok"] for c in r["checks"])
n_ck = len(r["checks"])
style_a.stats([
    ("Checks passed", f"{n_ok} / {n_ck}", "ok" if n_ok == n_ck else "bad"),
    ("Parts", f"{r['n_parts']}", ""),
    ("Steel weight (lb)", f"{r['weight']:,.1f}", ""),
    ("Display triangles", f"{r['stats'].get('tris', 0):,}", ""),
])
if n_ok < n_ck:
    st.error("✗ " + "; ".join(c["what"] for c in r["checks"] if not c["ok"]))

tab_v, tab_c, tab_p, tab_f = st.tabs(["3D model", "Checks", "Parts", "Files"])
with tab_v:
    st.caption("Drag to turn · scroll to zoom · the strip on the left switches assembled, exploded, section "
               "and x-ray · click a part to inspect it. Dimensions are measured from the solids.")
    mode = style_a.mode()
    html_page = engine.viewer_html([r["payload"]], style_a.viewer_css(mode), mode, d.label)
    _frame(html_page, 760)
with tab_c:
    style_a.checks_table(r["checks"])
    if r["notes"]:
        st.markdown("**Notes**")
        for n in r["notes"]:
            st.markdown(f"- {n}")
with tab_p:
    bom = r["bom"]
    if bom:
        rows = [{"Mark": p_.get("mark"), "Part": p_.get("name"), "Class": p_.get("cls"), "Qty": p_.get("qty"),
                 "Length (in)": (f"{p_['length']:.3f}" if p_.get("length") else None),
                 "Unit wt (lb)": (f"{p_['unit_wt']:,.1f}" if p_.get("unit_wt") else None),
                 "Total wt (lb)": (f"{p_['total_wt']:,.1f}" if p_.get("total_wt") else None)} for p_ in bom]
        style_a.data_table(rows, right=("Qty", "Length (in)", "Unit wt (lb)", "Total wt (lb)"))
    else:
        st.info("No parts list for this detail.")
with tab_f:
    st.markdown("Files are written from the same solids, in true millimetres.")
    c1, c2, c3, c4 = st.columns(4)
    c1.download_button("STEP", r["step"], f"{r['id']}.step", "application/step", width="stretch")
    if r["ifc"]:
        c2.download_button("IFC4", r["ifc"], f"{r['id']}.ifc", "application/x-step", width="stretch")
    else:
        c2.warning(f"IFC not written: {r['ifc_err']}")
    c3.download_button("Viewer page (HTML)", html_page, f"{r['id']}.html", "text/html", width="stretch")
    c4.download_button("Spec (JSON)", json.dumps(spec, indent=2, default=list), f"{r['id']}_spec.json",
                       "application/json", width="stretch")

st.caption("Geometry only — nothing in these details is designed for load, and no code check is made. "
           "Built on detail-twin by Devansh Patel (MIT).")
