"""Radar pictures of the strait for the page: evening passes of orbit 57, two a month, one brightness channel."""
import json, os
import numpy as np, pandas as pd
from PIL import Image
from config import *
from data.stac import passes
from data.read import read_pass, TO, BACK

SIDE, N = 92_160, 1152                        # metres, pixels: 80 m per pixel, brightest of 4 x 4
X0, Y1 = TO.transform(56.215, 26.885)[0] // PX * PX, TO.transform(56.6, 26.885)[1] // PX * PX  # top left corner

def lonlat():
    lo, la = BACK.transform([X0, X0 + SIDE, X0, X0 + SIDE], [Y1, Y1, Y1 - SIDE, Y1 - SIDE]); return min(lo), min(la), max(lo), max(la)

def chosen():
    """Full passes closest to the 8th and the 23rd of each month."""
    P = pd.DataFrame([dict(id=p["id"], t=p["time"]) for p in passes() if p["orbit"] == 57 and p["cover"] > .95]); P["d"] = pd.to_datetime(P.t, format="ISO8601").dt.tz_localize(None); out = []
    for m in pd.period_range("2024-01", "2026-11", freq="M"):  # pictures shown are at least three weeks old
        for day in (8, 23):
            g = P[(P.d.dt.to_period("M") == m)]; t = pd.Timestamp(m.year, m.month, day, 14)
            if len(g): out.append(g.id[(g.d - t).abs().idxmin()])
    return list(dict.fromkeys(out))

def main():
    D = DB / "views"; D.mkdir(exist_ok=True); P = {p["id"]: p for p in passes()}; bb = lonlat()
    for pid in chosen():
        f = D / f"{pid}.webp"
        if f.exists(): continue
        try: r, g = read_pass(P[pid], bb)
        except Exception as e: print("FAIL", pid, repr(e)[:120], flush=True); continue
        c, w = round((X0 - g[0]) / PX), round((g[1] - Y1) / PX); n = N * 4
        a = [v[w:w + n, c:c + n].reshape(N, 4, N, 4) for v in (r["vv"], r["vh"])]
        # sea speckle is averaged, hulls keep their brightest pixel: mean, lifted by the maximum where it stands well above
        db = lambda v: 10 * np.log10(np.maximum(v, 1e-6))
        u = np.clip((db(a[0].mean((1, 3))) + 26) / 34, 0, 1) * .5 + np.clip((db(a[1].mean((1, 3))) + 32) / 34, 0, 1) * .5
        hi = np.clip((db(a[1].max((1, 3))) + 26) / 22, 0, 1); m = a[1].max((1, 3)) > 12 * np.median(a[1].mean((1, 3)))
        u = np.where(m, np.maximum(u, hi), u)
        t = f.with_suffix(".tmp"); Image.fromarray((u * 255).astype(np.uint8)).save(t, "WEBP", quality=62, method=6); os.replace(t, f); print(pid, f.stat().st_size, flush=True)

if __name__ == "__main__": print(len(chosen())); main()
