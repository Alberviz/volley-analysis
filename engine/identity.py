import numpy as np
from scipy.cluster.vq import kmeans2
from scipy.optimize import linear_sum_assignment

K = 8
SHORTS_W = 0.7
TRACK_IOU = 0.3
MAX_GAP = 3
MIN_FRAMES = 8
MIN_ASSIGN = 2
SAME_PLAYER = 0.5


def feat(p):
    return np.r_[p["torso"], SHORTS_W * np.asarray(p["shorts"])]


def iou(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter + 1e-6)


def tracks(frames):
    done, live = [], []
    for fi, fr in enumerate(frames):
        used = set()
        for tr in sorted(live, key=lambda tr: -len(tr)):
            lf, lk = tr[-1]
            box = frames[lf]["people"][lk]["b"]
            best = max(((iou(box, q["b"]), k) for k, q in enumerate(fr["people"]) if k not in used), default=(0, None))
            if best[0] >= TRACK_IOU:
                tr.append((fi, best[1]))
                used.add(best[1])
        for k in range(len(fr["people"])):
            if k not in used:
                live.append([(fi, k)])
        still = []
        for tr in live:
            (done if fi - tr[-1][0] > MAX_GAP else still).append(tr)
        live = still
    return done + live


def our_tracks(frames, on_our_side):
    out = []
    for tr in tracks(frames):
        fs = [feat(frames[f]["people"][k]) for f, k in tr if sum(frames[f]["people"][k]["torso"])]
        if len(fs) >= MIN_ASSIGN and on_our_side(tr):
            out.append((tr, np.mean(fs, axis=0), len(fs)))
    return out


class Identity:
    def __init__(self, players, feats, seed=1):
        self.player_of, self.firma = {}, {}
        if not players:
            return
        X = np.asarray(feats)
        firmas = np.array([np.r_[pl["firma"]["torso"], SHORTS_W * np.asarray(pl["firma"]["shorts"])] for pl in players.values()])
        init = np.vstack([firmas, X[np.random.default_rng(seed).choice(len(X), K - len(firmas), replace=False)]])
        self.C, _ = kmeans2(X, init, minit="matrix", iter=30)
        cost = np.linalg.norm(firmas[:, None] - self.C[None], axis=2)
        rows, cols = linear_sum_assignment(cost)
        seed = {str(pid): c for pid, c in zip(np.array(list(players))[rows], cols)}
        for c in range(K):
            pid, d = min(((pid, np.linalg.norm(self.C[c] - self.C[s])) for pid, s in seed.items()), key=lambda x: x[1])
            if d < SAME_PLAYER:
                self.player_of[c] = pid
        self.firma = {str(pid): self.C[c].round(3).tolist() for pid, c in zip(np.array(list(players))[rows], cols)}

    def owner(self, f):
        if not self.player_of:
            return None
        return self.player_of.get(int(np.argmin(np.linalg.norm(self.C - f, axis=1))))

    def assign(self, trs):
        if not self.player_of:
            return {}
        cand = []
        for tr, f, _ in trs:
            d = np.linalg.norm(self.C - f, axis=1)
            c = int(np.argmin(d))
            if c in self.player_of:
                cand.append((d[c], self.player_of[c], tr))
        out, taken = {}, {}
        for _, pid, tr in sorted(cand, key=lambda v: v[0]):
            span = set(f for f, _ in tr)
            if any(span & s for s in taken.get(pid, [])):
                continue
            taken.setdefault(pid, []).append(span)
            for f, k in tr:
                out[(f, k)] = pid
        return out
