"""Every detail builds with its sample sizes and passes its own checks; the pole width
rule fails when the pole is too narrow; the viewer page has three.js inlined."""
import pytest

import engine

DETAILS = engine.registry()


@pytest.mark.parametrize("d", DETAILS, ids=[d.key for d in DETAILS])
def test_sample_builds_and_passes(d):
    r = engine.build(d, engine.default_spec(d))
    bad = [c["what"] for c in r["checks"] if not c["ok"]]
    assert not bad, bad
    assert r["step"] and r["ifc"]


def test_bent_matches_001_sheet_and_fails_narrow_pole():
    d = {x.key: x for x in DETAILS}["bent"]
    r = engine.build(d, engine.default_spec(d))
    fit = next(c for c in r["checks"] if c["what"].startswith("Thru-vang width"))
    assert "needs 8.7500" in fit["model"]                 # 001_3.5ft_SW sheet: 8.75 in
    s = dict(engine.default_spec(d), pole_af=8.5)
    r = engine.build(d, s)
    fit = next(c for c in r["checks"] if c["what"].startswith("Thru-vang width"))
    assert fit["ok"] is False


def test_three_piece_matches_sheet():
    d = {x.key: x for x in DETAILS}["three_piece"]
    r = engine.build(d, engine.default_spec(d))
    fit = next(c for c in r["checks"] if c["what"].startswith("Thru-vang width"))
    assert "needs 26.2500" in fit["model"]                # 3PIECE_BRKT v1.0.6 sample: 26.25 in


def test_viewer_page_is_self_contained():
    d = DETAILS[0]
    r = engine.build(d, engine.default_spec(d))
    page = engine.viewer_html([r["payload"]])
    assert "cdn.jsdelivr.net" not in page and "OrbitControls" in page
    assert "cdn.jsdelivr.net" not in engine.sample_sheet_html()
