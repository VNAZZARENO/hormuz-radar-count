"""All results: calibration, out-of-sample check, wartime reading, variants, anchorages. Writes output/results.json."""
import json
import numpy as np, pandas as pd
from config import *
from analysis import tracks, flow
from analysis.flow import *
from data.portwatch import load as portwatch

PATH_KM = {"ZE": 40.1, "ZW": 26.4}  # length of the lanes inside each zone: 38.8 km of latitude at 15 deg, 23.9 km of longitude at 25 deg
KN = 1.852

def speed(z, T): return PATH_KM[z] / (T * 24) / KN

def read(r, share, base="calib", when="war", n=4000):
    cal_r, w = period(r, base), period(r, when); cal = fit(cal_r, share); f = pooled(w, cal); a = w.groupby("zone").ais.mean().mean()
    out = dict(n=len(w), ships=float(w.N.sum()), flow=f, ais=a, ratio=f / a, **ratio_ci(cal_r, w, share, n=n))
    out["zones"] = {z: dict(n=len(g), N=g.N.mean(), b=cal[z][1], T_h=cal[z][0] * 24, knots=speed(z, cal[z][0]) if z in PATH_KM else None,
                            flow=read_flow(g.N, *cal[z]), ais=g.ais.mean()) for z, g in w.groupby("zone")}
    return out

def main():
    P, c = tracks.ships(); a = portwatch().n_total
    sh = json.loads((DB / "zones.json").read_text()); share = {z: sh[f"share_{z}"] for z in ("ZE", "ZW")}
    Z = {"Z" + k: v for k, v in ZONES.items()}
    r = counts(P, c, Z); r.to_parquet(DB / "counts.parquet"); c.to_parquet(DB / "ships.parquet"); P.to_parquet(DB / "passes.parquet")
    R = dict(passes=len(P), first=str(P.t.min()), last=str(P.t.max()), detections=len(c), portwatch_last=str(a.index.max().date()))
    R["valid"] = read(r, share, when="valid"); R["war"] = read(r, share)
    R["june25"] = read(r, share, when="june25", n=1000)
    z = R["war"]["zones"]; fz = [v["flow"] for v in z.values()]; R["band_ratio"] = max(fz) / min(fz)
    # paired difference between zones, block bootstrap
    rng = np.random.default_rng(2); w, cr = period(r, "war"), period(r, "calib"); q = []
    for _ in range(2000):
        ww, cc = resample(w, rng), resample(cr, rng); k = fit(cc, share); g = {z: x for z, x in ww.groupby("zone")}
        q.append(read_flow(g["ZE"].N, *k["ZE"]) / max(1e-6, read_flow(g["ZW"].N, *k["ZW"])))
    R["band_ratio_ci"] = np.percentile(q, [2.5, 97.5]).tolist()
    # by month
    cal = fit(cr, share); M = []
    for m, g in r.groupby(r.t.dt.strftime("%Y-%m")):
        if g.zone.nunique() < 2: continue
        lo, hi = [], []
        rg = np.random.default_rng(4); v = [pooled(pd.concat([x.iloc[rg.integers(0, len(x), len(x))] for _, x in g.groupby("zone")]), cal) for _ in range(500)]
        am = a[a.index.strftime("%Y-%m") == m]
        M.append(dict(month=m, radar=pooled(g, cal), lo=np.percentile(v, 5), hi=np.percentile(v, 95), ais=am.mean(), passes=len(g), ships=g.N.sum(), **{f"flow_{z}": read_flow(x.N, *cal[z]) for z, x in g.groupby("zone")}))
    M = pd.DataFrame(M); M.to_csv(OUT / "monthly.csv", index=False)
    # variants, all declared
    V = {"main": R["war"]["ratio"]}
    def var(name, rr, sh_=share, **k): x = read(rr, sh_, n=400, **k); V[name] = x["ratio"]; R.setdefault("variants", {})[name] = dict(ratio=x["ratio"], ci=x["ratio_ci"], flow=x["flow"], ais=x["ais"], valid=(lambda y: y["ratio"])(read(rr, sh_, when="valid", n=50)))
    for l in (70, 150): var(f"radar length {l} m and more", counts(P, c, Z, lmin=l))
    var("ships at rest kept", counts(P, c, Z, still=True))
    var("no background", r, {k: 0. for k in share}); var("background doubled", r, {k: 2 * v for k, v in share.items()})
    var("morning passes", r[r.t.dt.hour < 6]); var("evening passes", r[r.t.dt.hour > 6])
    var("VH contrast above 50", counts(P, c[c.pvh > 50], Z))
    var("calibrated on July 2025 to February 2026", r, base="valid")
    B = {k: v for k, v in BANDS.items() if k != "F"}; P2 = P.copy()
    var("bands of the original plan, no background", counts(P2, c, B), {k: 0. for k in B})
    for s in ("1A", "1C", "1D"):
        w2 = pd.concat([period(r, "calib"), period(r, "war")[period(r, "war").sat == s]]); x = read(w2, share, n=400); R["variants"][f"satellite {s} in wartime"] = dict(ratio=x["ratio"], ci=x["ratio_ci"], flow=x["flow"], ais=x["ais"], valid=None)
    lo = {}
    wm = period(r, "war"); base = period(r, "calib")
    for m in sorted(wm.t.dt.strftime("%Y-%m").unique()): lo[m] = read(pd.concat([base, wm[wm.t.dt.strftime("%Y-%m") != m]]), share, n=50)["ratio"]
    R["leave_one_month"] = lo
    # anchorages off Fujairah and Khor Fakkan
    f = P[(P.region == "E") & (P.seen_F > .9)]; k = c[c.in_F & ~c.fixed & (c.L >= MIN_LEN)]; F = pd.DataFrame(dict(t=f.t, n=k.groupby("pid").size().reindex(f.index).fillna(0)))
    F.to_parquet(DB / "fujairah.parquet"); R["fujairah"] = {p: dict(mean=float(period(F, p).n.mean()), sd=float(period(F, p).n.std()), n=len(period(F, p))) for p in PERIODS}
    (OUT / "results.json").write_text(json.dumps(R, indent=1, default=float))
    return R, M

if __name__ == "__main__":
    R, M = main(); print(json.dumps({k: v for k, v in R.items()}, indent=1, default=lambda x: round(float(x), 3))); print(M.round(2).to_string())
