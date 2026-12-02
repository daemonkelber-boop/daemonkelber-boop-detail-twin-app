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
    assert "needs 10.7500" in fit["model"]                # default: no vang reduction
    r = engine.build(d, dict(engine.default_spec(d), vang_red=2.0))
    fit = next(c for c in r["checks"] if c["what"].startswith("Thru-vang width"))
    assert "needs 8.7500" in fit["model"]                 # 001_3.5ft_SW sheet (2 in reduction): 8.75 in
    s = dict(engine.default_spec(d), pole_af=10.5)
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


def test_defaults_clearance_and_reduction():
    by = {x.key: x for x in DETAILS}
    for k, c in (("bent", "1 in."), ("three_piece", "1.5 in.")):
        spec = engine.default_spec(by[k])
        assert "clearance" not in spec and spec["vang_red"] == 0.0
        assert "arm_af_tip" in spec and "arm_len" in spec
        r = engine.build(by[k], spec)
        fit = next(c_ for c_ in r["checks"] if c_["what"].startswith("Thru-vang width"))
        assert f"c = {c.split()[0]} in." in fit["ref"]


def test_arm_tapers_to_tip():
    """3-piece sample: 22 in AF at the bracket face to 12 in AF at the tip, 17 ft long."""
    from build123d import Box, Pos

    import pole.connection_case as cc
    a = cc.build(cc.SPEC_3PC)
    arm = next(it for it in a.items if it.mark == "A1").world
    bb = arm.bounding_box()
    assert abs(bb.size.X - 204.0) < 1e-3

    def width_at(x):
        return (arm & (Pos(x, 0, 0) * Box(0.02, 60, 60))).bounding_box().size.Y
    assert abs(width_at(bb.min.X + 0.02) - 22.0) < 0.01
    assert abs(width_at(bb.max.X - 0.02) - 12.0) < 0.01
