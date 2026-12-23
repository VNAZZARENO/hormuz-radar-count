"""Blind hand check. `draw` writes unmarked radar views of random passes under neutral numbers; `score` compares the eye's list with the detector."""
import json, sys
import numpy as np, pandas as pd
from PIL import Image, ImageDraw
from config import *
from data.stac import passes
from data.read import read_pass, grid, TO, BACK

DIR = RAW / "hand"; K = 2  # 40 m per screen pixel, brightest of 2 x 2

def box(z):
    d = ZONES[z]; return (d["lon"][0], d["lat"][0], d["lon"][1] - (.15 if z == "E" else 0), min(d["lat"][1], 26.78))

def sample(n=6):
    """n passes per zone and period, drawn before any count is known."""
    rng = np.random.default_rng(20261223); P = [p for p in passes() if p["cover"] > .9]; out = []
    for z in ZONES:
        for lo, hi in ((PERIODS["calib"][0], PERIODS["valid"][1]), PERIODS["war"]):
            c = [p for p in P if p["region"] == z and lo <= p["date"] <= hi]; out += [(z, c[i]) for i in rng.choice(len(c), n, replace=False)]
    return [out[i] for i in rng.permutation(len(out))]

def draw():
    DIR.mkdir(parents=True, exist_ok=True); key = []
    for i, (z, p) in enumerate(sample()):
        key.append(dict(i=i, zone=z, pid=p["id"])); f = DIR / f"v{i:02d}.png"
        if f.exists(): continue
        r, g = read_pass(p, box(z)); H, W = g[2] // K, g[3] // K
        q = lambda a, lo, hi: (np.clip((10 * np.log10(np.maximum(a[:H * K, :W * K].reshape(H, K, W, K).max((1, 3)), 1e-6)) - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)
        im = Image.fromarray(np.dstack([q(r["vv"], -22, 6), q(r["vh"], -28, -6), q(r["vv"], -22, 6)])); d = ImageDraw.Draw(im)
        for x in range(0, W, 100): d.line([x, 0, x, 6], fill=(255, 255, 255)); d.text((x + 2, 6), str(x), fill=(255, 255, 255))
        for y in range(0, H, 100): d.line([0, y, 6, y], fill=(255, 255, 255)); d.text((8, y - 5), str(y), fill=(255, 255, 255))
        im.save(f); print(i, im.size, flush=True)
    (DIR / "key.json").write_text(json.dumps(key))

def score(tol=500, only="LS", save=True):
    """eye.json: {view: [[x, y, size], ...]}, size L for a clear large hull, S for a small or doubtful target."""
    eye = json.loads((ROOT / "analysis/eye.json").read_text()); c = pd.read_parquet(DB / "ships.parquet"); tp = fp = fn = 0; log = []; per = {}
    for k in json.loads((DIR / "key.json").read_text()):
        if str(k["i"]) not in eye: continue
        x0, y1, H, W = grid(box(k["zone"])); e = np.array([[x0 + x * K * PX, y1 - y * K * PX] for x, y, s in eye[str(k["i"])]]).reshape(-1, 2); size = [s for *_, s in eye[str(k["i"])]]
        z = ZONES[k["zone"]]; lon, lat = BACK.transform(e[:, 0], e[:, 1]) if len(e) else (np.array([]), np.array([]))
        inside = (lon > z["lon"][0]) & (lon < z["lon"][1]) & (lat > z["lat"][0]) & (lat < z["lat"][1])  # the picture is a little wider than the zone
        fx = c[(c.pid == k["pid"]) & c.fixed]; still = np.array([len(fx) > 0 and np.hypot(fx.x - q[0], fx.y - q[1]).min() < tol for q in e], bool)  # platforms, removed on purpose
        d = c[(c.pid == k["pid"]) & c["in_Z" + k["zone"]] & ~c.fixed & (c.L >= 60)]
        d = d[(d.x > x0) & (d.x < x0 + W * PX) & (d.y < y1) & (d.y > y1 - H * PX)]; big = d.L.values >= MIN_LEN
        D = np.hypot(d.x.values[:, None] - e[None, :, 0], d.y.values[:, None] - e[None, :, 1]) if len(d) and len(e) else np.full((len(d), len(e)), 1e9)
        m = (D < tol) & np.array([s in only for s in size], bool)[None]; a = int(m.any(1)[big].sum()) if len(e) else 0; f = int(big.sum()) - a
        miss = [j for j in range(len(e)) if size[j] == "L" and inside[j] and not still[j] and not (m[:, j].any() if len(d) else False)]
        tp += a; fp += f; fn += len(miss); w = "war" if k["pid"].split("_")[1] >= "2026-03" else "before"; q = per.setdefault(w, [0, 0, 0]); q[0] += a; q[1] += f; q[2] += len(miss)
        if f or miss: log.append((k["i"], "false", [(round((X - x0) / 40), round((y1 - Y) / 40), round(l), round(v)) for X, Y, l, v, ok, b in zip(d.x, d.y, d.L, d.pvh, m.any(1) if len(e) else np.zeros(len(d), bool), big) if b and not ok], "missed", [eye[str(k["i"])][j] for j in miss]))
    from scipy.stats import beta
    ci = lambda a, b: [float(beta.ppf(.025, a, b + 1)) if a else 0., float(beta.ppf(.975, a + 1, b)) if b else 1.]
    out = dict(tp=tp, fp=fp, fn=fn, precision=tp / (tp + fp), precision_ci=ci(tp, fp), recall=tp / (tp + fn), recall_ci=ci(tp, fn), by_period=per, log=log)
    if save:
        out["strict"] = {k: score(save=False, **a)  for k, a in (("within 200 m", dict(tol=200)), ("clear hulls only", dict(only="L")))}
        for v in out["strict"].values(): v.pop("log")
        (OUT / "handcheck.json").write_text(json.dumps(out, indent=1))
    return out

def by_eye(n=4000):
    """Second path to the key figure, without the detector: large hulls counted by eye on the blind views, before the war and since."""
    from analysis.flow import ais_at
    from data.portwatch import load
    eye = json.loads((ROOT / "analysis/eye.json").read_text()); T = {p["id"]: p["time"] for p in passes()}; a = load().n_total; rows = []
    for k in json.loads((DIR / "key.json").read_text()):
        if str(k["i"]) not in eye: continue
        z = ZONES[k["zone"]]; x0, y1, H, W = grid(box(k["zone"])); q = [BACK.transform(x0 + x * K * PX, y1 - y * K * PX) for x, y, s in eye[str(k["i"])] if s == "L"]
        t = pd.to_datetime(pd.Series([T[k["pid"]]]), format="ISO8601").dt.tz_localize(None)
        rows.append(dict(zone=k["zone"], war=str(t[0]) >= "2026-03", N=sum(z["lon"][0] < u < z["lon"][1] and z["lat"][0] < v < z["lat"][1] for u, v in q), ais=float(ais_at(t, a)[0])))
    d = pd.DataFrame(rows); rng = np.random.default_rng(5)
    def ratio(d): m = d.groupby(["war", "zone"])[["N", "ais"]].mean(); s, b = m.groupby("war").N.sum(), m.groupby("war").ais.mean(); return s[True] / s[False] * b[False] / b[True], s[True] / s[False] * b[False]
    boot = [ratio(pd.concat([g.iloc[rng.integers(0, len(g), len(g))] for _, g in d.groupby(["war", "zone"])])) for _ in range(n)]
    r, f = ratio(d); out = dict(views=len(d), hulls_before=int(d.N[~d.war].sum()), hulls_war=int(d.N[d.war].sum()), ratio=r, ratio_ci=np.percentile([x for x, _ in boot], [2.5, 97.5]).tolist(), flow=f, flow_ci=np.percentile([x for _, x in boot], [2.5, 97.5]).tolist())
    (OUT / "by_eye.json").write_text(json.dumps(out, indent=1)); return out

if __name__ == "__main__":
    print(draw() if sys.argv[1] == "draw" else json.dumps([score(), by_eye()], indent=1))
