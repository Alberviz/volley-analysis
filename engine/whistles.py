import json
import subprocess
import sys

import numpy as np

SR = 16000
N = 1024
HOP = 400
FMIN, FMAX = 2500, 4800
TONAL = 40
MIN_DUR = 0.07
JOIN = 0.35


def main(video, t0, t1, out_path):
    t0, t1 = float(t0), float(t1)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t0), "-to", str(t1), "-i", video, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32)
    win = np.hanning(N).astype(np.float32)
    F = np.fft.rfftfreq(N, 1 / SR)
    band = (F > FMIN) & (F < FMAX)
    idx = np.arange(0, len(x) - N, HOP)
    hits = []
    for s in range(0, len(idx), 4096):
        chunk = np.stack([x[i:i + N] * win for i in idx[s:s + 4096]])
        S = np.abs(np.fft.rfft(chunk, axis=1))[:, band]
        ton = S.max(1) / (np.median(S, 1) + 1e-6)
        for k in np.nonzero(ton > TONAL)[0]:
            hits.append((t0 + idx[s + k] / SR, float(ton[k])))
    events = []
    for t, v in hits:
        if events and t - events[-1]["t1"] <= JOIN:
            events[-1]["t1"] = t
            events[-1]["peak"] = max(events[-1]["peak"], v)
        else:
            events.append({"t": round(t, 2), "t1": t, "peak": v})
    events = [{"t": e["t"], "dur": round(e["t1"] - e["t"] + N / SR, 2), "peak": round(e["peak"])} for e in events if e["t1"] - e["t"] + N / SR >= MIN_DUR]
    json.dump(events, open(out_path, "w"))
    print(len(events))


if __name__ == "__main__":
    main(*sys.argv[1:])
