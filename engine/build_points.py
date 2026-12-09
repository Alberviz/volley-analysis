import json
import sys

PRE = 16.0
POST = 1.0


def main(score_path, fix_path, out_path):
    evs = json.load(open(score_path))
    fix = json.load(open(fix_path))
    drop = {(d["t"], d["side"]) for d in fix.get("drop", [])}
    evs = [e for e in evs if (e["t"], e["side"]) not in drop] + fix.get("add", [])
    evs.sort(key=lambda e: e["t"])
    points, score, cur_set, n = [], {"home": 0, "away": 0}, None, 0
    for e in evs:
        if e["set"] != cur_set:
            cur_set, score = e["set"], {"home": 0, "away": 0}
        score[e["side"]] += 1
        n += 1
        prev_t = points[-1]["t_score"] if points and points[-1]["set"] == e["set"] else e["t"] - 40
        t0 = max(e["t"] - PRE, prev_t + 2.0)
        points.append({"id": n, "set": e["set"], "t_score": e["t"], "t0": round(t0, 2), "t1": round(e["t"] + POST, 2), "winner": e["side"], "home": score["home"], "away": score["away"], "inferred": bool(e.get("inferred"))})
    json.dump(points, open(out_path, "w"), indent=1)
    for s in sorted({p["set"] for p in points}):
        last = [p for p in points if p["set"] == s][-1]
        print("set", s, last["home"], "-", last["away"], "puntos", sum(p["set"] == s for p in points))


if __name__ == "__main__":
    main(*sys.argv[1:])
