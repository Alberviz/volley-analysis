import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FPS = 5
GAP_S = 9.0
ZONE_X = {"receptora": -3.0, "central": 0.0, "opuesto": 3.0}


def sets_plan(rng):
    plan, sides = [], {}
    for n, (target, partial) in enumerate([(25, False), (12, True)], 1):
        home = away = 0
        pts = []
        while True:
            if partial and max(home, away) >= target:
                break
            if not partial and max(home, away) >= target and abs(home - away) >= 2:
                break
            if rng.random() < 0.53:
                home += 1
                pts.append("home")
            else:
                away += 1
                pts.append("away")
        plan.append((n, pts, partial))
        sides[str(n)] = 1 if n % 2 else -1
    return plan, sides


def action(rng, t, kind, team, sign, player, players):
    y = rng.uniform(0.3, 1.4) if kind in ("spike", "block") else rng.uniform(4.0, 8.0)
    if kind == "serve":
        y = 8.6
    side = sign if team == "us" else -sign
    pl = players.get(player)
    x = ZONE_X.get(pl["rol"], 0.0) + rng.uniform(-1.1, 1.1) if pl else rng.uniform(-4.0, 4.0)
    e = {"t": round(t, 2), "type": kind, "frames": rng.randint(3, 9), "by": "pose", "player": player, "team": team,
         "box": [0, 0, 0, 0], "X": round(x * (1 if side > 0 else -1), 2), "Y": round(y * side, 2)}
    if pl and kind in ("spike", "block"):
        e["jump"] = round(rng.uniform(0.42, 0.78), 2)
        e["reach"] = round(pl["alcance_parado_m"] + e["jump"], 2)
    return e


def rally(rng, t0, serving, winner, sign, players):
    ids = list(players)
    mine = lambda: rng.choice(ids) if rng.random() < 0.4 else None
    other = {"us": "them", "them": "us"}
    evs, t, team = [action(rng, t0 + 1.0, "serve", serving, sign, mine() if serving == "us" else None, players)], t0 + 2.2, other[serving]
    first = True
    for _ in range(rng.randint(1, 3)):
        who = (lambda: mine()) if team == "us" else (lambda: None)
        evs.append(action(rng, t, "reception" if first else "defense", team, sign, who(), players))
        evs.append(action(rng, t + 1.3, "set", team, sign, None, players))
        evs.append(action(rng, t + 2.5, "spike", team, sign, who(), players))
        if rng.random() < 0.5:
            evs.append(action(rng, t + 2.8, "block", other[team], sign, mine() if team == "them" else None, players))
        first, team, t = False, other[team], t + 4.0
    keep = [e for e in evs if e["type"] in ("serve", "spike", "block") or rng.random() < 0.15]
    last = next((e for e in reversed(keep) if e["type"] in ("spike", "block")), None)
    return keep, (last["player"] if last and last["team"] == winner and last["player"] else None), t + 1.0


def build(seed=7):
    rng = random.Random(seed)
    players = json.loads((ROOT / "players.example.json").read_text())
    for p in players.values():
        p.pop("firma", None)
    plan, sides = sets_plan(rng)
    points, t, pid, serving = [], 20.0, 0, "us"
    for n, seq, _ in plan:
        home = away = 0
        t += 60.0
        for w in seq:
            pid += 1
            home, away = home + (w == "home"), away + (w == "away")
            won = w == "home"
            evs, closer, t1 = rally(rng, t, serving, "us" if won else "them", sides[str(n)], players)
            ours = [e for e in evs if e["team"] == "us" and e["player"]]
            level = 3 if closer else 2 if any(e["type"] in ("spike", "block") for e in ours) else 1 if any(e["team"] == "us" for e in evs) else 0
            points.append({"id": pid, "set": n, "t_score": round(t1, 2), "t0": round(t, 2), "t1": round(t1, 2), "winner": w, "home": home, "away": away,
                           "inferred": False, "start": "saque", "serving": serving, "won": won, "events": evs,
                           "players": sorted({e["player"] for e in ours}), "seen": [k for k in players if rng.random() < 0.97],
                           "closer": closer, "highlight": {"level": level}})
            serving = "us" if won else "them"
            t = t1 + GAP_S
    sets = [{"n": n, "home": sum(w == "home" for w in seq), "away": sum(w == "away" for w in seq), **({"partial": True} if partial else {})} for n, seq, partial in plan]
    meta = {"home": "Local", "away": "Visitante", "us": "home", "video": "demo.mp4", "sets": sets}
    return {"meta": meta, "players": players, "our_side": sides, "points": points}, t + 5.0


def video(out, match, dur):
    text = lambda s, size, color, y, a, b: f"drawtext=font=Sans:text='{s}':fontsize={size}:fontcolor={color}:x=(w-text_w)/2:y={y}:enable='between(t,{a},{b})'"
    marks = [text("Vídeo de ejemplo", 22, "0x77828f", 300, 0, dur)]
    for p in match["points"]:
        marks.append(text(f"Punto {p['id']}", 64, "0xe9edf3", 130, p["t0"], p["t1"]))
        marks.append(text(f"Set {p['set']}   {p['home']}-{p['away']}", 30, "0xa3adbb", 210, p["t0"], p["t1"]))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x11151c:s=640x360:r={FPS}:d={dur:.1f}",
                    "-vf", ",".join(marks), "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(out)], check=True)


def main(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    match, dur = build()
    (out / "match.json").write_text(json.dumps(match, ensure_ascii=False))
    shutil.copy(ROOT / "players.example.json", out / "players.json")
    video(out / "demo.mp4", match, dur)
    print(f"{len(match['points'])} puntos, {dur / 60:.0f} min de vídeo de ejemplo en {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
