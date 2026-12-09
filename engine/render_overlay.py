import json
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BALL = (255, 216, 74)
TOM = (255, 93, 82)
INK = (233, 237, 243)
FONT_DIR = "../assets/fonts/"


def chip(draw, x, y, label, value, col, f_lab, f_val):
    w = max(draw.textlength(label, font=f_lab), draw.textlength(value, font=f_val)) + 40
    x = min(max(x, 12), 1920 - w - 12)
    y = min(max(y, 12), 1080 - 100)
    draw.rounded_rectangle([x, y, x + w, y + 92], 16, fill=(8, 10, 14, 215))
    draw.text((x + 20, y + 10), label, font=f_lab, fill=col)
    draw.text((x + 20, y + 38), value, font=f_val, fill=INK)


def main(video, demo_path, out_path, slow=2.0):
    D = json.load(open(demo_path))
    f_lab = ImageFont.truetype(FONT_DIR + "BarlowCondensed-SemiBold.ttf", 24)
    f_val = ImageFont.truetype(FONT_DIR + "BarlowCondensed-Bold.ttf", 40)
    AF, AT = D["arc_frames"], np.array(D["arc_t"])
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(fps / float(slow)), "-i", "-", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_path], stdin=subprocess.PIPE)
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        t = D["clip_t0"] + i / fps
        i += 1
        img = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).convert("RGBA")
        over = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(over)
        fi = min(range(len(AF)), key=lambda k: abs(AF[k]["t"] - t))
        if AF[0]["t"] - 0.05 <= t:
            pts = AF[fi]["pts"]
            n = int((AT <= t).sum())
            vis = [tuple(p) for p in pts[:n]]
            if len(vis) > 1:
                dr.line(vis, fill=BALL + (255,), width=6, joint="curve")
            for k in range(0, n, 6):
                x, y = pts[k]
                dr.ellipse([x - 5, y - 5, x + 5, y + 5], fill=BALL + (255,))
            if t >= D["apex_t"]:
                ax, ay = pts[D["apex_i"]]
                chip(dr, ax - 100, ay - 120, "ÁPICE" if ay > 130 else "ÁPICE (FUERA DE CUADRO)", f"{D['apex']:.2f} m".replace(".", ","), BALL, f_lab, f_val)
            if t >= D["t_contact"]:
                cx, cy = pts[-1]
                dr.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], outline=INK + (255,), width=5)
                dr.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=INK + (255,))
                chip(dr, cx + 40, cy - 10, "REMATE RIVAL", f"{D['contact']['height_m']:.2f} m · ≈{D['spike']['avg_kmh']} km/h".replace(".", ","), INK, f_lab, f_val)
                chip(dr, cx - 60, cy + 110, f"BLOQUEO · {D.get('name', '').upper()}", f"salto {round(D['jump'] * 100)} cm · manos {D['block_reach']:.2f} m".replace(".", ","), TOM, f_lab, f_val)
            if t >= D["t_start"]:
                chip(dr, 1500, 940, "COLOCACIÓN RIVAL · " + f"{D['flight']:.2f} s".replace(".", ","), f"{D['speed']:.1f} m/s · {round(D['elev'])}°".replace(".", ","), BALL, f_lab, f_val)
        out = Image.alpha_composite(img, over).convert("RGB")
        proc.stdin.write(np.asarray(out).tobytes())
    proc.stdin.close()
    proc.wait()
    print(i)


if __name__ == "__main__":
    main(*sys.argv[1:])
