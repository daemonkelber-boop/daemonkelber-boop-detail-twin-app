# Detail Twin — Streamlit app

Structural details as exact solids in the browser. Pick a detail, edit every size it is built
from, and the app rebuilds the solids, measures the checks on them, and shows the 3D model
(turn, explode, section, x-ray) with STEP and IFC4 downloads in true millimetres.

Built on [detail-twin](https://github.com/dp8l/detail-twin) (build123d / OpenCascade, IfcOpenShell,
three.js). Style: **Style A – Dark Engineering**, dark by default, with a light-mode switch in the sidebar.

## Details

| Group | Detail | Source |
|---|---|---|
| Pole arm connections | Bent bracket (thru-vangs, U bracket, arm, bolts) | Sizes and width chain per Arm Connection Design v2.0.2 (sample: 001_3.5ft_SW, entered with vang reduction 0) |
| Pole arm connections | 3-piece bracket (thru-vangs, legs, face plate, arm, bolts) | Per 3PIECE_BRKT v1.0.6 (its sample) |
| detail-twin samples | Shear tab, coped beam to girder, footing and pedestal, wood hold-down, one-bay frame, and the published sheet | Unchanged from detail-twin; in the sidebar's collapsed "detail-twin samples" dropdown |

The pole details build a 12-sided tapered pole segment with the vang slots, the vangs, the bracket,
the arm shaft tapered from its base to its tip AF and rising by the arm rise over the horizontal arm
length (F-F or P-P; its end is cut to sit flat on the bracket face; rise and length are dimensioned), and
the bolts, one-sided or two-sided. The clearance c is not an input: 1.0 in. for a bent bracket and
1.5 in. for a 3-piece bracket (Mathcad sheet values). The vang reduction defaults to 0.
Checks measured on the solids:

- **Thru-vang width fit**: clear gap vang-to-pole-wall each side ≥ c, i.e.
  `pole AF ≥ w_vang_outer + 2 (t_pole + c)` (the Mathcad rule)
- Bracket-to-vang fit-up gap (1/16 in.), arm seated on the bracket face, sloped arm footprint within
  the face height, arm and weld on the
  flat of a bent bracket (or within a 3-piece face), top edge distance, interference of every pair

Bolts 5/8, 3/4 and 7/8 in. come from the detail-twin bolt table; other sizes are drawn as plain
shanks and flagged. Welds are not modelled.

**Geometry only.** Nothing is designed for load and no code check is made.

## Run locally

```bash
python -m venv .venv && . .venv/bin/activate      # Python 3.11 or 3.12
pip install -r requirements.txt
streamlit run app.py
pytest -q
```

## Deploy on Streamlit Community Cloud

New app → this repo, branch `main`, file `app.py`. In **Advanced settings** pick **Python 3.12**.
`packages.txt` installs the OpenGL/X11 libraries OpenCascade links against. The first deploy
takes several minutes (build123d, OpenCascade and IfcOpenShell wheels are large).

## Layout

```
app.py            Streamlit UI
engine.py         detail registry, spec override, build, STEP/IFC, viewer page
style_a.py        Style A tokens and components for Streamlit
pole/             arm_connection.py (Mathcad width chain), parts.py, connection_case.py
detailtwin/ cases/ viewer/   vendored detail-twin (see NOTICE.md)
```
