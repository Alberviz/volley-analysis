import bisect
import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from geom import Camera, Registration, apply_h
from identity import MIN_FRAMES, Identity, feat, our_tracks, tracks
from pose_actions import detect as pose_detect, double_blocks, facing_blocks
from ball_autolabel import not_shoes
from touches import contacts
from stillness import still_end
from ball_flight import flights, path_px, spike_hit

ID_THR = 0.9
HAND_FRAC = 0.108
COURT_W = 9.0
LOOK_BACK = 30.0
MIN_RALLY = 3.0
SERVE_LEAD = 1.0
STILL_LEAD = 2.0
BALL_SAME_S = 0.7
SERVE_BALL_S = 0.8
SERVE_BALL_MIN = 2
LOCAL = 4
CONTACT_LOOK = 0.8


def iou(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter + 1e-6)


def court_sides(known, sets):
    if not known:
        known = {min(sets): 1}
    s0 = min(known)
    return {s: known.get(s, known[s0] * (-1) ** (s - s0)) for s in sets}


def serving_team(prev, p, serve):
    if prev and prev["set"] == p["set"] and prev["home"] + prev["away"] == p["home"] + p["away"] - 1:
        return "us" if prev["won"] else "them"
    return serve["team"] if serve else None


def rally(evs, t_score, fixed_t0, not_before=0.0, still=None, serving=None):
    serves = [e for e in evs if e["type"] == "serve" and e["t"] <= t_score - MIN_RALLY]
    serve = serves[-1] if serves else None
    if serve:
        t0 = max(round(serve["t"] - SERVE_LEAD, 2), not_before)
    elif still is not None:
        t0 = max(round(still - STILL_LEAD, 2), not_before)
    else:
        t0 = fixed_t0
    evs = [e for e in evs if e["t"] >= t0 and (e["type"] != "serve" or e is serve)]
    rally_started = False
    for e in evs:
        server = serve["team"] if serve else serving
        first = not rally_started and (server is None or e["team"] != server)
        if e["type"] == "dig":
            e["type"] = "reception" if first else "defense"
        elif e["type"] == "set" and e.get("by") == "balón" and first:
            e["type"] = "reception"
        if e["type"] != "serve":
            rally_started = True
    return t0, serve, evs


def serve_has_ball(box, t, frames, window):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    n = 0
    for fr, bs in zip(frames, window):
        if abs(fr["t"] - t) <= SERVE_BALL_S:
            n += any(x0 - 0.5 * w < (b[0] + b[2]) / 2 < x1 + 0.5 * w and y0 - 1.2 * h < (b[1] + b[3]) / 2 < y0 + 0.4 * h for b in bs)
    return n >= SERVE_BALL_MIN


class Scan:
    def __init__(self, path, reg):
        self.frames = []
        with open(path) as fh:
            for l in fh:
                self.frames.append(json.loads(l))
        self.t = [f["t"] for f in self.frames]
        self.reg = reg

    def near(self, t):
        i = bisect.bisect_left(self.t, t)
        js = [j for j in (i - 1, i) if 0 <= j < len(self.t)]
        return self.frames[min(js, key=lambda j: abs(self.t[j] - t))] if js else None

    def window(self, a, b):
        return self.frames[bisect.bisect_left(self.t, a):bisect.bisect_right(self.t, b)]


def sig_dist(p, firma):
    return float(np.abs(np.array(p["torso"]) - firma["torso"]).sum() + 0.7 * np.abs(np.array(p["shorts"]) - firma["shorts"]).sum())


def identify(frame, players):
    out = {}
    for pid, pl in players.items():
        ds = [(sig_dist(p, pl["firma"]), k) for k, p in enumerate(frame["people"])]
        if ds:
            d, k = min(ds)
            if d < ID_THR:
                out[k] = pid
    return out


def ground_of(cam, H, p):
    kp = np.array(p["kp"])
    ank = kp[[15, 16]]
    ank = ank[ank[:, 2] > 0.3]
    if not len(ank):
        return None
    x, y = cam.ground(*apply_h(H, ank[:, 0].mean(), ank[:, 1].max()))
    return x - COURT_W / 2, y


def track_person(scan, t, box, a, b):
    seq = []
    for direction, frames in ((-1, scan.window(a, t)[::-1]), (1, scan.window(t, b))):
        cur = box
        for fr in frames:
            best = max(fr["people"], key=lambda p: iou(p["b"], cur), default=None)
            if best is None or iou(best["b"], cur) < 0.3:
                break
            cur = best["b"]
            seq.append((fr["t"], fr, best))
    return sorted(seq, key=lambda x: x[0])


def jump_reach(cam, reg, seq, height, standing):
    stand, best = None, None
    for t, fr, p in seq:
        H = reg.at(t)
        if H is None:
            continue
        kp = np.array(p["kp"])
        if (kp[[15, 16], 2] > 0.3).all():
            g = ground_of(cam, H, p)
            v = kp[[15, 16], 1].max()
            if g and (stand is None or v > stand[0]):
                stand = (v, g)
    if stand is None:
        return None
    Y = stand[1][1]
    for t, fr, p in seq:
        H = reg.at(t)
        if H is None:
            continue
        kp = np.array(p["kp"])
        k = int(np.argmin(kp[[9, 10], 1]))
        if kp[9 + k, 2] < 0.3 or kp[7 + k, 2] < 0.3:
            continue
        W = cam.on_plane_y(*apply_h(H, *kp[9 + k, :2]), Y)
        E = cam.on_plane_y(*apply_h(H, *kp[7 + k, :2]), Y)
        f = W - E
        tip = W + f / (np.linalg.norm(f) + 1e-9) * HAND_FRAC * height
        h = -tip[2]
        if 1.2 < h < 3.8 and (best is None or h > best):
            best = h
    if best is None or (standing and not 0.1 <= best - standing <= 1.1):
        return None
    return {"reach": round(best, 2), "jump": round(best - standing, 2) if standing else None, "X": round(stand[1][0], 2), "Y": round(Y, 2)}


def load_balls(path):
    out = {}
    if path:
        with open(path) as fh:
            for line in fh:
                r = json.loads(line)
                out[r["t"]] = r["balls"]
    return out


def main(points_path, scan_path, regs_path, cam_path, players_path, meta_path, out_path, balls_path=None, spike_balls_path=None):
    balls = load_balls(balls_path)
    near_hits = load_balls(spike_balls_path)
    dense = {"t": sorted(near_hits), "balls": near_hits} if near_hits else None
    cam = Camera(cam_path)
    reg = Registration(regs_path)
    players = json.load(open(players_path))
    meta = json.load(open(meta_path))
    points = json.load(open(points_path))
    scan = Scan(scan_path, reg)
    sides = {}
    for p in points:
        for fr in scan.window(p["t0"], p["t1"])[::5]:
            H = reg.at(fr["t"])
            if H is None:
                continue
            for k, pid in identify(fr, players).items():
                g = ground_of(cam, H, fr["people"][k])
                if g and abs(g[1]) < 10:
                    sides.setdefault(p["set"], []).append(np.sign(g[1]))
    our_sign = court_sides({s: (1 if np.mean(v) >= 0 else -1) for s, v in sides.items()}, {p["set"] for p in points})

    def side_of(fr, q):
        H = reg.at(fr["t"])
        g = ground_of(cam, H, q) if H is not None else None
        return None if g is None or abs(g[1]) > 10 or abs(g[0]) > 6 else int(np.sign(g[1]))

    per_point = {}
    prev_end = 0.0
    for p in points:
        frames = scan.window(max(prev_end, p["t_score"] - LOOK_BACK), p["t1"])
        prev_end = p["t_score"]
        mine = our_sign[p["set"]]

        def ours(tr, frames=frames, mine=mine):
            s = [side_of(frames[f], frames[f]["people"][k]) for f, k in tr[::4]]
            s = [x for x in s if x is not None]
            return bool(s) and np.mean(np.array(s) == mine) > 0.5

        every = tracks(frames)
        per_point[p["id"]] = (frames, every, our_tracks(frames, every, ours))
    ident = Identity(players, [f for _, _, trs in per_point.values() for _, f, n in trs if n >= MIN_FRAMES])
    out_points = []
    for p in points:
        frames, every, trs = per_point[p["id"]]
        ids = ident.assign(trs)
        ft = [f["t"] for f in frames]
        mine = our_sign[p["set"]]
        all_tr = [tr for tr in every if len(tr) >= 4]
        track_of = {fk: n for n, tr in enumerate(all_tr) for fk in tr}
        tr_side = []
        for tr in all_tr:
            s = [side_of(frames[f], frames[f]["people"][k]) for f, k in tr[::4]]
            s = [x for x in s if x is not None]
            tr_side.append(None if not s else ("us" if np.mean(np.array(s) == mine) > 0.5 else "them"))

        def ground_near(tr, f, grounded=None, frames=frames):
            near = [(ff, kk) for ff, kk in tr if abs(ff - f) <= 8]
            if grounded and any(ff in grounded for ff, _ in near):
                near = [(ff, kk) for ff, kk in near if ff in grounded]
            gs = []
            for ff, kk in near:
                H = reg.at(frames[ff]["t"])
                g = ground_of(cam, H, frames[ff]["people"][kk]) if H is not None else None
                if g:
                    gs.append(g)
            return tuple(float(v) for v in np.median(np.array(gs), axis=0)) if gs else None

        def ref_y(f, y, frames=frames):
            H = reg.at(frames[f]["t"])
            return None if H is None else float(apply_h(H, 960.0, y)[1])

        window = [not_shoes(balls.get(fr["t"], fr["balls"]), fr["people"]) for fr in frames]
        Hs = [reg.at(fr["t"]) for fr in frames]
        cands = []
        for n, tr in enumerate(all_tr):
            for e in pose_detect(frames, tr, lambda f, grounded, tr=tr: ground_near(tr, f, grounded), ref_y):
                if e["type"] != "serve" or serve_has_ball(frames[e["fi"]]["people"][e["k"]]["b"], e["t"], frames, window):
                    cands.append({**e, "tr": n})
        for c in contacts(frames, window, Hs):
            n = track_of.get((c["fi"], c["k"]))
            if n is None:
                continue
            typ = c["kind"]
            if any(e["tr"] == n and abs(e["t"] - c["t"]) < BALL_SAME_S and (e["type"] == typ or e["type"] in ("spike", "block")) for e in cands):
                continue
            g = ground_near(all_tr[n], c["fi"])
            if g is None:
                continue
            cands.append({"fi": c["fi"], "k": c["k"], "t": c["t"], "type": typ, "n": 0, "X": g[0], "Y": g[1], "tr": n, "ball": c["ball"]})
        evs = []
        for c in cands:
            person = frames[c["fi"]]["people"][c["k"]]
            team = tr_side[c["tr"]] or ("us" if np.sign(c["Y"]) == mine else "them")
            who = ids.get((c["fi"], c["k"])) if team == "us" else None
            if who:
                near = [feat(frames[f]["people"][k]) for f, k in all_tr[c["tr"]] if abs(f - c["fi"]) <= LOCAL and sum(frames[f]["people"][k]["torso"])]
                if near and ident.owner(np.mean(near, axis=0)) != who:
                    who = None
            typ = c["type"]
            ev = {"t": c["t"], "type": typ, "frames": c["n"], "by": "balón" if "ball" in c else "pose", "player": who, "team": team, "box": [round(v) for v in person["b"]], "X": round(c["X"], 2), "Y": round(c["Y"], 2)}
            if who and typ in ("spike", "block"):
                pl = players[who]
                jr = jump_reach(cam, reg, track_person(scan, c["t"], person["b"], c["t"] - 0.9, c["t"] + 0.5), pl["estatura_m"], pl.get("alcance_parado_m"))
                if jr:
                    ev.update(jr)
            evs.append(ev)
        evs.sort(key=lambda x: x["t"])
        facing_blocks(evs)
        double_blocks(evs)
        still = still_end(frames, p["t_score"] - MIN_RALLY)
        prev = out_points[-1] if out_points else None
        t0, serve, evs = rally(evs, p["t_score"], p["t0"], prev["t1"] if prev else 0.0, still, serving_team(prev, p, None))
        a = bisect.bisect_left(ft, t0)
        segs = flights(window[a:], Hs[a:], ft[a:])
        for e in evs:
            if e["type"] == "spike":
                hit = spike_hit(cam, reg, track_person(scan, e["t"], e["box"], e["t"] - CONTACT_LOOK, e["t"] + CONTACT_LOOK), segs, e["t"], e["Y"], dense)
                if hit:
                    e["hit"] = hit
        seen = sorted({pid for (f, _), pid in ids.items() if frames[f]["t"] >= t0})
        won = p["winner"] == meta["us"]
        ours = [e for e in evs if e["player"]]
        last_attack = next((e for e in reversed(evs) if e["type"] in ("spike", "block")), None)
        closer = last_attack["player"] if won and last_attack else None
        level = 3 if closer else 2 if any(e["type"] in ("spike", "block") for e in ours) else 1 if ours else 0
        out_points.append({**p, "t0": t0, "start": "saque" if serve else "quietud" if still is not None else "fijo", "serving": serving_team(prev, p, serve), "won": won, "events": evs, "players": sorted({e["player"] for e in ours}), "seen": seen, "closer": closer, "highlight": {"level": level}, "ball": [path_px(s) for s in segs]})
    data = {"meta": meta, "players": {k: {kk: vv for kk, vv in v.items() if kk not in ("firma", "muestras")} for k, v in players.items()}, "our_side": our_sign, "points": out_points}
    json.dump(data, open(out_path, "w"), ensure_ascii=False)
    print(len(out_points), "puntos; lados", our_sign)
    for pid in players:
        es = [e for p in out_points for e in p["events"] if e["player"] == pid]
        by = {}
        for e in es:
            by[e["type"]] = by.get(e["type"], 0) + 1
        print(pid, "acciones", by, "puntos con toque", sum(pid in p["players"] for p in out_points), "visto en", sum(pid in p["seen"] for p in out_points), "cierra", sum(p["closer"] == pid for p in out_points))


if __name__ == "__main__":
    main(*sys.argv[1:])
