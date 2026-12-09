import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("demo", Path(__file__).resolve().parent.parent / "scripts" / "demo.py")
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


def test_demo_match_is_consistent():
    match, dur = demo.build()
    pts = match["points"]
    for s in match["meta"]["sets"]:
        last = [p for p in pts if p["set"] == s["n"]][-1]
        assert (last["home"], last["away"]) == (s["home"], s["away"])
    for a, b in zip(pts, pts[1:]):
        assert a["t1"] < b["t0"] < b["t1"] <= dur
        if a["set"] == b["set"]:
            assert b["serving"] == ("us" if a["won"] else "them")
    assert set(match["players"]) == {e["player"] for p in pts for e in p["events"] if e["player"]}
    assert all(p["closer"] in (None, *match["players"]) for p in pts)


def test_demo_is_deterministic():
    assert demo.build()[0] == demo.build()[0]
