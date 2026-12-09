import json
import mimetypes
import os
import re
import subprocess
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHUNK = 1 << 20
EXPORT_MAX_S = 3600
EXPORT_MAX_SEGS = 400


class Handler(SimpleHTTPRequestHandler):
    project = None

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT / "app"), **kw)

    def log_message(self, *a):
        pass

    def video_name(self):
        match = self.project / "match.json"
        if match.exists():
            return json.loads(match.read_text())["meta"]["video"]
        return sorted(p.name for p in self.project.glob("*.mp4"))[0]

    def do_GET(self):
        if self.path.startswith("/api/match"):
            return self.send_file(self.project / "match.json", "application/json")
        if self.path.startswith("/api/video"):
            video = self.project / self.video_name()
            return self.send_file(video, mimetypes.guess_type(video.name)[0] or "video/mp4")
        if self.path == "/api/setup":
            return self.send_file(self.project / "setup" / "frames.json", "application/json")
        m = re.fullmatch(r"/api/exports/([a-z0-9-]{1,60}\.mp4)", self.path)
        if m:
            return self.send_file(self.project / "exports" / m.group(1), "video/mp4", attachment=True)
        m = re.fullmatch(r"/api/setup/(f\d+\.jpg)", self.path)
        if m:
            return self.send_file(self.project / "setup" / m.group(1), "image/jpeg")
        if self.path == "/api/players":
            path = self.project / "players.json"
            return self.send_json(json.loads(path.read_text()) if path.exists() else {})
        return super().do_GET()

    def do_POST(self):
        if self.path == "/api/analyze":
            args, missing = analyze_args(self.project)
            if missing:
                return self.send_json({"error": "Faltan en la carpeta del partido: " + ", ".join(missing)}, 409)
            r = subprocess.run([sys.executable, str(ROOT / "engine" / "build_match.py"), *args], cwd=self.project, capture_output=True, text=True)
            if r.returncode:
                return self.send_json({"error": r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "build_match falló"}, 500)
            (self.project / "match.json.tmp").replace(self.project / "match.json")
            return self.send_json({"ok": True, "log": r.stdout.strip()})
        if self.path == "/api/export":
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                name = req.get("name", "")
                if not re.fullmatch(r"[a-z0-9-]{1,60}", name):
                    raise ValueError("nombre de montaje no válido")
                video = self.project / self.video_name()
                out = self.project / "exports" / f"{name}.mp4"
                cmd = export_cmd(video, req.get("segs"), out, has_audio(video))
            except (ValueError, TypeError, AttributeError) as e:
                return self.send_json({"error": str(e)}, 400)
            out.parent.mkdir(exist_ok=True)
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                return self.send_json({"error": r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "ffmpeg falló"}, 500)
            return self.send_json({"url": f"/api/exports/{name}.mp4"})
        if self.path == "/api/setup":
            r = subprocess.run([sys.executable, str(ROOT / "engine" / "setup_frames.py"), ".", self.video_name()], cwd=self.project, capture_output=True, text=True)
            if r.returncode:
                return self.send_json({"error": r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "setup_frames falló"}, 500)
            return self.send_file(self.project / "setup" / "frames.json", "application/json")
        self.send_error(404)

    def do_PUT(self):
        if self.path == "/api/players":
            try:
                players = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                valid_players(players)
            except (ValueError, TypeError) as e:
                return self.send_json({"error": str(e)}, 400)
            tmp = self.project / "players.json.tmp"
            tmp.write_text(json.dumps(players, ensure_ascii=False, indent=1))
            tmp.replace(self.project / "players.json")
            return self.send_json(players)
        self.send_error(404)

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path, ctype, attachment=False):
        if not path.exists():
            self.send_error(404)
            return
        size = path.stat().st_size
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        m = re.match(r"bytes=(\d*)-(\d*)", rng or "")
        if m:
            if m.group(1):
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
            else:
                start = size - int(m.group(2))
            end = min(end, size - 1)
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        if attachment:
            self.send_header("Content-Disposition", f'attachment; filename="{path.name}"')
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        with open(path, "rb") as fh:
            fh.seek(start)
            left = end - start + 1
            try:
                while left > 0:
                    buf = fh.read(min(CHUNK, left))
                    if not buf:
                        break
                    self.wfile.write(buf)
                    left -= len(buf)
            except (BrokenPipeError, ConnectionResetError):
                pass


OPTIONAL_INPUTS = ("balls.jsonl", "spike_balls.jsonl")


def analyze_args(project):
    cams = sorted(p.name for p in project.glob("cam_ref*.json"))
    need = ["points.json", "scan.jsonl", "regs.jsonl", cams[0] if len(cams) == 1 else "cam_ref*.json (uno)", "players.json", "meta.json"]
    missing = [n for n in need if not (project / n).exists()]
    optional = [n if (project / n).exists() else "" for n in OPTIONAL_INPUTS]
    while optional and not optional[-1]:
        optional.pop()
    args = need + ["match.json.tmp"] + optional
    return args, missing


def export_cmd(video, segs, out, audio=True):
    if not isinstance(segs, list) or not 0 < len(segs) <= EXPORT_MAX_SEGS:
        raise ValueError("el montaje no tiene tramos o tiene demasiados")
    cmd, total = ["ffmpeg", "-y", "-v", "error"], 0.0
    for s in segs:
        a, b = (float(v) for v in s)
        if not 0 <= a < b:
            raise ValueError(f"tramo no válido: {a}–{b}")
        total += b - a
        cmd += ["-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", str(video)]
    if total > EXPORT_MAX_S:
        raise ValueError("el montaje pasa de una hora")
    n = len(segs)
    streams = "".join(f"[{i}:v][{i}:a]" if audio else f"[{i}:v]" for i in range(n))
    graph = f"{streams}concat=n={n}:v=1:a={int(audio)}[v]" + ("[a]" if audio else "")
    cmd += ["-filter_complex", graph, "-map", "[v]"] + (["-map", "[a]", "-c:a", "aac", "-b:a", "128k"] if audio else [])
    return cmd + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-movflags", "+faststart", str(out)]


def has_audio(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    return bool(r.stdout.strip())


def valid_players(players):
    if not isinstance(players, dict):
        raise ValueError("players.json tiene que ser un objeto")
    for pid, p in players.items():
        if not isinstance(p, dict):
            raise ValueError(f"{pid}: tiene que ser un objeto")
        if not re.fullmatch(r"[a-z0-9_-]{1,40}", pid):
            raise ValueError(f"identificador no válido: {pid}")
        if not isinstance(p.get("nombre"), str) or not p["nombre"].strip():
            raise ValueError(f"{pid}: falta el nombre")
        for k in ("estatura_m", "alcance_parado_m"):
            if p.get(k) is not None and not (0.5 < float(p[k]) < 3.5):
                raise ValueError(f"{pid}: {k} fuera de rango")
        firma = p.get("firma")
        if not (isinstance(firma, dict) and all(isinstance(firma.get(k), list) and len(firma[k]) == 7 for k in ("torso", "shorts"))):
            raise ValueError(f"{pid}: firma de color incompleta")


def main(project_dir, port=8770):
    Handler.project = Path(project_dir).resolve()
    srv = ThreadingHTTPServer(("127.0.0.1", int(port)), Handler)
    print(f"http://127.0.0.1:{port}")
    srv.serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
