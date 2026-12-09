import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

from stillness import still_end


def frames_with(speeds, fps=15):
    out, xs = [], [100.0, 400.0, 700.0, 1000.0]
    for i, v in enumerate(speeds):
        xs = [x + v * 200 for x in xs]
        out.append({"t": i / fps, "people": [{"b": [x, 300, x + 80, 500]} for x in xs]})
    return out


def test_still_end_is_when_the_players_start_moving_after_waiting():
    f = frames_with([0.05] * 30 + [0.0] * 60 + [0.05] * 60)
    assert abs(still_end(f, 99) - 90 / 15) < 0.6


def test_no_still_stretch_means_no_estimate():
    f = frames_with([0.05] * 150)
    assert still_end(f, 99) is None
