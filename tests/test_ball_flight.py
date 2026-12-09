import numpy as np

from ball_flight import path_px, runs, split


def parabola(f0, n, x0=100.0, y0=500.0, vx=12.0, vy=-30.0, g=2.0):
    return {f0 + i: (x0 + vx * i, y0 + vy * i + 0.5 * g * i * i) for i in range(n)}


def test_runs_break_at_missing_frames():
    assert runs({1: 0, 2: 0, 3: 0, 7: 0, 8: 0}) == [[1, 2, 3], [7, 8]]


def test_one_parabola_is_one_flight():
    pts = parabola(0, 12)
    assert split(sorted(pts), pts) == [list(range(12))]


def test_a_touch_splits_the_flight():
    pts = parabola(0, 10)
    x, y = pts[9]
    pts.update({10 + i: (x - 15.0 * (i + 1), y - 25.0 * (i + 1) + 1.0 * (i + 1) ** 2) for i in range(9)})
    segs = split(sorted(pts), pts)
    assert len(segs) == 2
    assert segs[0][0] == 0 and segs[1][-1] == 18


def test_short_flights_are_dropped():
    pts = parabola(0, 4)
    assert split(sorted(pts), pts) == []


def test_path_is_sampled_at_30_hz_in_pixels():
    t = np.arange(0, 1.0 + 1e-9, 1 / 15)
    seg = {"t": t, "cx": np.polyfit(t, 100 + 300 * t, 2), "cy": np.polyfit(t, 500 - 400 * t + 490 * t * t, 2)}
    t0, xy = path_px(seg)
    assert t0 == 0.0
    assert len(xy) == 2 * 31
    assert xy[:2] == [100, 500] and xy[-2:] == [400, 590]
