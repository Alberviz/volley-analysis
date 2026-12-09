import bisect
import json

import cv2
import numpy as np


class Camera:
    def __init__(self, path):
        c = json.load(open(path))
        self.K = np.array(c["K"], float)
        self.rvec = np.array(c["rvec"], float).reshape(3)
        self.tvec = np.array(c["tvec"], float).reshape(3)
        self.R, _ = cv2.Rodrigues(self.rvec)
        self.C = -self.R.T @ self.tvec
        self.Kinv = np.linalg.inv(self.K)
        self.Hg_inv = np.linalg.inv(self.K @ np.column_stack([self.R[:, 0], self.R[:, 1], self.tvec]))

    def ground(self, u, v):
        w = self.Hg_inv @ np.array([u, v, 1.0])
        return float(w[0] / w[2]), float(w[1] / w[2])

    def ray(self, u, v):
        return self.R.T @ self.Kinv @ np.array([u, v, 1.0])

    def on_plane_y(self, u, v, y0):
        d = self.ray(u, v)
        return self.C + (y0 - self.C[1]) / d[1] * d

    def project(self, P):
        pr, _ = cv2.projectPoints(np.asarray(P, float).reshape(-1, 3), self.rvec, self.tvec, self.K, None)
        return pr.reshape(-1, 2)


class Registration:
    def __init__(self, path, max_gap=0.45):
        rows = [json.loads(l) for l in open(path)]
        rows = [r for r in rows if r["H"] is not None]
        rows.sort(key=lambda r: r["t"])
        self.t = [r["t"] for r in rows]
        self.H = [np.array(r["H"], float) / r["H"][2][2] for r in rows]
        self.max_gap = max_gap

    def at(self, t):
        i = bisect.bisect_left(self.t, t)
        cands = [j for j in (i - 1, i) if 0 <= j < len(self.t)]
        if not cands:
            return None
        if len(cands) == 2 and self.t[cands[1]] - self.t[cands[0]] <= 2 * self.max_gap:
            a, b = cands
            w = (t - self.t[a]) / max(self.t[b] - self.t[a], 1e-6)
            return self.H[a] * (1 - w) + self.H[b] * w
        j = min(cands, key=lambda k: abs(self.t[k] - t))
        return self.H[j] if abs(self.t[j] - t) <= self.max_gap else None


def apply_h(H, x, y):
    q = H @ np.array([x, y, 1.0])
    return float(q[0] / q[2]), float(q[1] / q[2])
