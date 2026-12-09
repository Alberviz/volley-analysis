import json
import sys

import cv2
import numpy as np

COURT_W = 9.0
NET_H = 2.43

SEEDS = {
    "left": ((0, 730), (660, 350)),
    "right": ((1330, 440), (1920, 970)),
    "center": ((420, 492), (1290, 515)),
    "att_near": ((250, 590), (1360, 628)),
    "att_far": ((560, 428), (1330, 445)),
}
NET_TAPE = ((360, 214), (1460, 241))
CORNERS = {
    ("left", "center"): (0.0, 0.0),
    ("left", "att_near"): (0.0, 3.0),
    ("left", "att_far"): (0.0, -3.0),
    ("right", "center"): (COURT_W, 0.0),
    ("right", "att_near"): (COURT_W, 3.0),
    ("right", "att_far"): (COURT_W, -3.0),
}


def yellow_mask(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    return cv2.inRange(hsv, (18, 90, 120), (38, 255, 255))


def refine_line(mask, p, q, band=10):
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    ys, xs = np.nonzero(mask)
    pts = np.stack([xs, ys], 1).astype(float)
    dist = np.abs((pts - p) @ n)
    t = ((pts - p) @ d) / (d @ d)
    sel = pts[(dist < band) & (t > -0.1) & (t < 1.1)]
    if len(sel) < 30:
        return p, q, 0
    vx, vy, x0, y0 = cv2.fitLine(sel.astype(np.float32), cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
    a = np.array([x0, y0])
    v = np.array([vx, vy])
    return a, a + v * 100, len(sel)


def intersect(l1, l2):
    (p1, q1), (p2, q2) = l1, l2
    A = np.array([q1 - p1, -(q2 - p2)]).T
    s = np.linalg.solve(A, p2 - p1)
    return p1 + s[0] * (q1 - p1)


def solve_camera(img_pts, world_pts, size):
    h, w = size
    best = None
    obj = np.array([[x, y, 0.0] for x, y in world_pts], np.float64)
    tape_img = np.array(NET_TAPE, float)
    tape_dir = tape_img[1] - tape_img[0]
    tape_n = np.array([-tape_dir[1], tape_dir[0]]) / np.linalg.norm(tape_dir)
    for f in np.linspace(0.5 * w, 3.0 * w, 251):
        K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]])
        ok, rvec, tvec = cv2.solvePnP(obj, np.array(img_pts, np.float64), K, None, flags=cv2.SOLVEPNP_ITERATIVE)
        if not ok:
            continue
        proj, _ = cv2.projectPoints(obj, rvec, tvec, K, None)
        rep = np.linalg.norm(proj.reshape(-1, 2) - np.array(img_pts), axis=1).mean()
        tape3d = np.array([[x, 0.0, -NET_H] for x in np.linspace(0, COURT_W, 7)])
        tp, _ = cv2.projectPoints(tape3d, rvec, tvec, K, None)
        tape_err = np.abs((tp.reshape(-1, 2) - tape_img[0]) @ tape_n).mean()
        score = rep + tape_err
        if best is None or score < best[0]:
            best = (score, f, rvec, tvec, rep, tape_err)
    return best


def draw(img, K, rvec, tvec):
    out = img.copy()
    segs = []
    for y in (-9, -3, 0, 3, 9):
        segs.append(((0, y, 0), (COURT_W, y, 0), (0, 255, 0)))
    for x in (0, COURT_W):
        segs.append(((x, -9, 0), (x, 9, 0), (0, 255, 0)))
    segs.append(((0, 0, -NET_H), (COURT_W, 0, -NET_H), (255, 0, 255)))
    for x in (0, COURT_W):
        segs.append(((x, 0, 0), (x, 0, -NET_H), (255, 0, 255)))
    for a, b, c in segs:
        p, _ = cv2.projectPoints(np.array([a, b], float), rvec, tvec, K, None)
        p = p.reshape(-1, 2).astype(int)
        cv2.line(out, tuple(p[0]), tuple(p[1]), c, 2)
    return out


def main(frame_path, out_json, out_img):
    img = cv2.imread(frame_path)
    mask = yellow_mask(img)
    lines = {}
    for k, (p, q) in SEEDS.items():
        a, b, n = refine_line(mask, p, q)
        lines[k] = (a, b)
        print(k, n)
    img_pts, world_pts = [], []
    for (l1, l2), wp in CORNERS.items():
        ip = intersect(lines[l1], lines[l2])
        img_pts.append(ip.tolist())
        world_pts.append(wp)
    score, f, rvec, tvec, rep, tape_err = solve_camera(img_pts, world_pts, img.shape[:2])
    h, w = img.shape[:2]
    K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]])
    print(f"f={f:.0f} reproj={rep:.2f}px tape={tape_err:.2f}px")
    json.dump({"K": K.tolist(), "rvec": rvec.ravel().tolist(), "tvec": tvec.ravel().tolist(),
               "img_pts": img_pts, "world_pts": world_pts, "axes": "X a lo largo de la red (0..9), Y hacia la camara desde la red, Z negativo hacia arriba"},
              open(out_json, "w"), indent=1)
    cv2.imwrite(out_img, draw(img, K, rvec, tvec))


if __name__ == "__main__":
    main(*sys.argv[1:])
