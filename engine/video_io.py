import json
import math
import subprocess

import numpy as np


def probe(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-show_entries", "format=duration", "-of", "json", video], capture_output=True, text=True).stdout
    d = json.loads(out)
    s = d["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return {"w": int(s["width"]), "h": int(s["height"]), "fps": float(num) / float(den), "duration": float(d["format"]["duration"])}


def grid(t, fps):
    return round(t, 3) if fps is None else round(round(t * fps) / fps, 3)


def frames(video, t0, t1, fps, gray=False):
    info = probe(video)
    k0 = math.ceil(t0 * fps - 1e-6)
    start = k0 / fps
    depth = 1 if gray else 3
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.4f}", "-to", f"{t1:.4f}", "-i", video, "-vf", f"fps={fps}:round=up", "-f", "rawvideo", "-pix_fmt", "gray" if gray else "bgr24", "-"]
    size = info["w"] * info["h"] * depth
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=size * 2)
    i = 0
    try:
        while True:
            raw = p.stdout.read(size)
            if len(raw) < size:
                break
            shape = (info["h"], info["w"]) if gray else (info["h"], info["w"], 3)
            yield round((k0 + i) / fps, 3), np.frombuffer(raw, np.uint8).reshape(shape)
            i += 1
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


def frame_at(video, t):
    info = probe(video)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", video, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(info["h"], info["w"], 3)
