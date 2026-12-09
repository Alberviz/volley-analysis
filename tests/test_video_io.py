import subprocess

import numpy as np
import pytest

from video_io import frame_at, frames, probe


@pytest.fixture(scope="module")
def numbered_video(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("v") / "numbered.mp4")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:r=60:d=1", "-vf", "geq=lum='16+N*3':cb=128:cr=128",
         "-c:v", "libx264", "-qp", "0", "-g", "60", "-pix_fmt", "yuv444p", path],
        check=True,
    )
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    levels = np.frombuffer(raw, np.uint8).reshape(-1, 64 * 64).mean(1)
    return path, levels


def frame_number(levels, img):
    img = img if img.ndim == 2 else img[..., 1]
    return int(np.argmin(np.abs(levels - img.mean())))


def test_probe(numbered_video):
    info = probe(numbered_video[0])
    assert info["fps"] == 60
    assert info["w"] == 64


def test_frames_land_on_the_grid_and_show_that_exact_frame(numbered_video):
    path, levels = numbered_video
    got = list(frames(path, 0.2, 0.8, 15, gray=True))
    assert [t for t, _ in got] == [round(k / 15, 3) for k in range(3, 12)]
    assert [frame_number(levels, img) for _, img in got] == [round(t * 60) for t, _ in got]


def test_frame_at_is_exact(numbered_video):
    path, levels = numbered_video
    for t in (0.1, 0.25, 0.5, 0.9):
        assert frame_number(levels, frame_at(path, t)) == round(t * 60)
