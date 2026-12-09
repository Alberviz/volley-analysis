import io
import re
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def python_comments(path):
    toks = tokenize.generate_tokens(io.StringIO(path.read_text()).readline)
    return [(t.start[0], t.string) for t in toks if t.type == tokenize.COMMENT and not t.string.startswith("#!")]


def web_comments(path):
    pat = re.compile(r"^\s*(//|/\*)")
    return [(i, l.strip()) for i, l in enumerate(path.read_text().splitlines(), 1) if pat.match(l)]


def test_code_has_no_explanatory_comments():
    found = []
    for p in sorted((ROOT / "engine").glob("*.py")) + sorted((ROOT / "tests").glob("*.py")):
        found += [(p.name, n, c) for n, c in python_comments(p)]
    for p in sorted((ROOT / "app").glob("*.js")) + sorted((ROOT / "app").glob("*.css")):
        found += [(p.name, n, c) for n, c in web_comments(p)]
    found = [f for f in found if "docs/" not in f[2]]
    assert not found, "La documentación es la fuente de verdad (AGENTS.md): sin comentarios en el código. " + "; ".join(f"{a}:{b} {c}" for a, b, c in found[:10])
