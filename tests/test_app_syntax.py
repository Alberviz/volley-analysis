import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="node no está instalado")
def test_app_scripts_parse(tmp_path):
    for js in sorted((ROOT / "app").glob("*.js")):
        mjs = tmp_path / (js.stem + ".mjs")
        mjs.write_text(js.read_text())
        r = subprocess.run(["node", "--check", str(mjs)], capture_output=True, text=True)
        assert r.returncode == 0, js.name + ": " + r.stderr


@pytest.mark.skipif(shutil.which("node") is None, reason="node no está instalado")
def test_modes_split_points_by_who_serves(tmp_path):
    script = tmp_path / "t.mjs"
    script.write_text(
        "import { buildModel, buildModes } from '" + (ROOT / "app" / "model.js").as_uri() + "';\n"
        "const ev = (t) => ({ t, type: 'spike', team: 'us', player: null });\n"
        "const pt = (id, serving) => ({ id, set: 1, t0: id * 20, t1: id * 20 + 10, home: id, away: 0, won: true, serving, events: [ev(id * 20 + 5)], players: [], seen: [] });\n"
        "const m = buildModel({ meta: { home: 'A', away: 'B', us: 'home', sets: [] }, players: {}, points: [pt(1, null), pt(2, 'us'), pt(3, 'them')] });\n"
        "const modes = Object.fromEntries(buildModes(m).map((x) => [x.id, x.segs ? x.segs.length : null]));\n"
        "console.log(JSON.stringify(modes));\n"
    )
    r = subprocess.run(["node", str(script)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert '"recv":1' in r.stdout and '"serve":1' in r.stdout and '"points":3' in r.stdout
