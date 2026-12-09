import numpy as np

STILL = 0.012
STILL_S = 2.5
SMOOTH = 7
MIN_H = 120
MIN_PEOPLE = 3


def motion(a, b):
    if not a or not b:
        return None
    A = np.array([[(p["b"][0] + p["b"][2]) / 2, p["b"][3]] for p in a])
    B = np.array([[(p["b"][0] + p["b"][2]) / 2, p["b"][3], p["b"][3] - p["b"][1]] for p in b])
    big = B[:, 2] > MIN_H
    if big.sum() < MIN_PEOPLE:
        return None
    d = np.hypot(B[:, None, 0] - A[None, :, 0], B[:, None, 1] - A[None, :, 1]).min(1) / B[:, 2]
    return float(np.median(d[big]))


def still_end(frames, t_end):
    fr = [f for f in frames if f["t"] < t_end]
    raw = [motion(fr[i - 1]["people"], fr[i]["people"]) for i in range(1, len(fr))]
    ts = [f["t"] for f in fr[1:]]
    end, run0 = None, None
    for k in range(len(raw)):
        w = [v for v in raw[max(0, k - SMOOTH):k + SMOOTH + 1] if v is not None]
        if w and np.mean(w) <= STILL:
            if run0 is None:
                run0 = ts[k]
        else:
            if run0 is not None and ts[k] - run0 >= STILL_S:
                end = ts[k]
            run0 = None
    return end
