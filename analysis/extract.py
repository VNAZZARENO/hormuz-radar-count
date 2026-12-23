"""Every pass: read at 20 m, detect, keep candidates, sea statistics and a small preview. Usage: python -m analysis.extract K N"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
from PIL import Image
from config import *
from data.stac import passes, href
from data.read import grid, read_box, BACK
from data.land import build
from analysis.detect import detect, sea_mask, COLS

def band_masks(reg, g):
    x0, y1, H, W = g; res = {}
    yy = y1 - (np.arange(0, H, 10) + .5) * PX; xx = x0 + (np.arange(0, W, 10) + .5) * PX
    X, Y = np.meshgrid(xx, yy); lon, lat = BACK.transform(X, Y)
    for k, b in {**BANDS, **{'Z' + k: v for k, v in ZONES.items()}}.items():
        if b["region"] == reg: res[k] = (lon >= b["lon"][0]) & (lon < b["lon"][1]) & (lat >= b["lat"][0]) & (lat < b["lat"][1])
    return res

def keep(write, f):
    """Atomic write: a crash leaves either the old file or the whole new one."""
    t = f.with_name("." + f.name + ".tmp"); write(t)
    with open(t, "rb+") as h: os.fsync(h.fileno())
    os.replace(t, f)

# parts of each region that are read: the strait itself and the anchorages off Fujairah
PARTS = {"E": [(56.20, 26.00, 57.15, 26.95), (56.33, 25.03, 56.77, 25.52)], "W": [(55.45, 26.05, 56.20, 26.95)]}

def windows(reg, g):
    """Row and column slices of the region grid, on multiples of the 48-pixel background cell."""
    out = []
    for bb in PARTS[reg]:
        x0, y1, H, W = grid(bb); r, c = (g[1] - y1) / PX, (x0 - g[0]) / PX
        r0, r1 = max(0, int(r // 48 * 48)), min(g[2], int(-(-(r + H) // 48) * 48)); c0, c1 = max(0, int(c // 48 * 48)), min(g[3], int(-(-(c + W) // 48) * 48))
        out.append((r0, r1, c0, c1))
    return out

def one(p, land, sea, bm):
    G = grid(REGIONS[p["region"]]); k = 6; HH, WW = G[2] // k, G[3] // k
    prev = np.zeros((HH, WW, 3), np.uint8); D = []; seen = np.zeros(sea[::10, ::10].shape, bool); lev = {q: np.zeros(seen.shape, np.float32) for q in ("vv", "vh")}
    for r0, r1, c0, c1 in windows(p["region"], G):
        g = (G[0] + c0 * PX, G[1] - r0 * PX, r1 - r0, c1 - c0)
        jobs = [(pol, it) for pol in ("vv", "vh") for it in p["items"]]
        im = {}
        with ThreadPoolExecutor(4) as ex:
            for (pol, _), a in zip(jobs, ex.map(lambda j: read_box(href(j[1], j[0], "sentinel-1-rtc"), g), jobs)):
                if pol not in im: im[pol] = a
                else: np.copyto(im[pol], a, where=im[pol] == 0)
        o, ok, _ = detect(im["vv"], im["vh"], sea[r0:r1, c0:c1])
        d = pd.DataFrame(o, columns=COLS).astype(np.float32); d["row"] += r0; d["col"] += c0; D.append(d)
        i, j = np.arange(-r0 % 10, r1 - r0, 10), np.arange(-c0 % 10, c1 - c0, 10); I, J = np.ix_((i + r0) // 10, (j + c0) // 10)
        seen[I, J] = ok[np.ix_(i, j)]
        for q in lev: lev[q][I, J] = im[q][np.ix_(i, j)]
        h, w = (min(r1, HH * k) - r0) // k, (min(c1, WW * k) - c0) // k
        q = lambda a, lo, hi: (np.clip((10 * np.log10(np.maximum(a[:h * k, :w * k].reshape(h, k, w, k).max((1, 3)), 1e-6)) - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)
        v = q(im["vv"], -25, 5); prev[r0 // k:r0 // k + h, c0 // k:c0 // k + w] = np.dstack([v, q(im["vh"], -32, -5), v])
    d = pd.concat(D, ignore_index=True)
    d["lon"], d["lat"] = BACK.transform(G[0] + (d.col.values + .5) * PX, G[1] - (d.row.values + .5) * PX)
    d.insert(0, "pid", p["id"]); keep(d.to_parquet, DB / "cand" / (p["id"] + ".parquet"))
    st = dict(pid=p["id"])
    for z, b in bm.items():
        s = sea[::10, ::10] & b; o = seen & b
        st[f"seen_{z}"] = o.sum() / max(1, s.sum())
        for pol in lev: st[f"{pol}_{z}"] = float(np.median(lev[pol][o])) if o.any() else np.nan
    keep(lambda f: Image.fromarray(prev).save(f, "WEBP", quality=60), DB / "quick" / (p["id"] + ".webp"))
    keep(pd.DataFrame([st]).to_parquet, DB / "stat" / (p["id"] + ".parquet"))
    return len(d)

def main(k=0, n=1):
    for s in ("cand", "stat", "quick"): (DB / s).mkdir(exist_ok=True)
    P = pd.Series(passes()).sample(frac=1, random_state=1).tolist()[k::n]; ctx = {}; done = 0
    f = RAW / 'hand/key.json'; first = {q['pid'] for q in json.loads(f.read_text())} if f.exists() else set()
    P.sort(key=lambda p: (p['id'] not in ('E_2024-02-22_93_1A', 'E_2025-04-17_93_1A'), p['id'] not in first))  # passes needed by the checks come first
    for i, p in enumerate(P):
        if (DB / "stat" / (p["id"] + ".parquet")).exists(): continue
        reg = p["region"]
        if reg not in ctx: land = build(reg); ctx[reg] = (land, sea_mask(land), band_masks(reg, grid(REGIONS[reg])))
        t = time.time()
        try: c = one(p, *ctx[reg])
        except Exception as e: print("FAIL", p["id"], repr(e)[:200], flush=True); time.sleep(5); continue
        print(i, len(P), p["id"], c, round(time.time() - t, 1), flush=True); done += 1
        if done == 10: os.execv(sys.executable, [sys.executable, '-W', 'ignore', '-m', 'analysis.extract', str(k), str(n)])  # frees the memory held by the readers

if __name__ == "__main__": main(*map(int, sys.argv[1:3]))
