"""Diagnostics looked at after the verdict: why the pre-war check fails, and what survives. Writes output/diagnostics.json. None of it changes a pass mark."""
import json
import numpy as np, pandas as pd
from config import *
from analysis.flow import *
from data.portwatch import load as portwatch

def main():
    r = pd.read_parquet(DB / "counts.parquet"); sh = json.loads((DB / "zones.json").read_text()); share = {z: sh[f"share_{z}"] for z in ("ZE", "ZW")}; a = portwatch().n_total; D = {}
    cal, val, war = (period(r, k) for k in ("calib", "valid", "war")); k = fit(cal, share); one = lambda d, z: d[d.zone == z]
    ratio = lambda w, c=cal, s=share: pooled(w, fit(c, s)) / w.groupby("zone").ais.mean().mean()
    # each zone alone, and with its background doubled
    for z in ("ZE", "ZW"):
        for m in (1, 2):
            s = {z: share[z] * m}; w = one(war, z); D[f"{z} background x{m}"] = dict(flow=pooled(w, fit(one(cal, z), s)), ratio=ratio(w, one(cal, z), s), **ratio_ci(one(cal, z), w, s, n=1000), before=ratio(one(val, z), one(cal, z), s))
    # east side without the waters near the Iranian coast (east of 57 E), where ships bound for Bandar Abbas or waiting may sit
    n = lambda d: one(d, "ZE").assign(N=lambda q: q.N - q.off, off=0.); D["ZE without the coast of Iran"] = dict(ratio=ratio(n(war), n(cal)), before=ratio(n(val), n(cal)), **ratio_ci(n(cal), n(war), share, n=1000))
    # satellites side by side before the war (1C arrives in 2025) and since
    D["satellites"] = {p: {s: dict(n=len(g), radar=pooled(g, k), ais=float(g.ais.mean()), sea_db=float(g.sea.mean())) for s, g in d.groupby("sat") if g.zone.nunique() == 2} for p, d in (("valid", val), ("war", war))}
    c = val[val.t >= "2025-08-01"]; q = []; rng = np.random.default_rng(3)
    if {"1A", "1C"} <= set(c.sat):
        for _ in range(1000): b = resample(c, rng); g = {s: x for s, x in b.groupby("sat")}; q.append(pooled(g["1C"], k) / pooled(g["1A"], k))
        D["1C over 1A before the war"] = dict(ratio=pooled(c[c.sat == "1C"], k) / pooled(c[c.sat == "1A"], k), ci=np.percentile(q, [2.5, 97.5]).tolist())
    # winter: November to February against the other months, before the war
    pre = r[r.t < "2026-02-28"]; w = pre.t.dt.month.isin([11, 12, 1, 2]); f = lambda d: pooled(d[d.t.dt.month.isin([11, 12, 1, 2])], k) / pooled(d[~d.t.dt.month.isin([11, 12, 1, 2])], k); q = [f(resample(pre, rng)) for _ in range(1000)]
    D["winter over rest"] = dict(radar=f(pre), radar_ci=np.percentile(q, [2.5, 97.5]).tolist(), ais=float(pre[w].ais.mean() / pre[~w].ais.mean()))
    v = val[~val.t.dt.month.isin([11, 12, 1, 2])]; D["valid without winter"] = dict(ratio=ratio(v), **ratio_ci(cal, v, share, n=1000), n=len(v)); v = val[val.t.dt.month.isin([11, 12, 1, 2])]; D["valid winter only"] = dict(ratio=ratio(v), **ratio_ci(cal, v, share, n=1000), n=len(v))
    # sea state
    e = one(war, "ZE"); D["sea state correlation"] = {z: {p: float(np.corrcoef(one(d, z).N, one(d, z).sea)[0, 1]) for p, d in (("calib", cal), ("war", war))} for z in ("ZE", "ZW")}
    # windows of outside counts
    for n, lo, hi in (("Kpler 1 Mar to 19 May", "2026-03-01", "2026-05-20"), ("Lloyd's 13 Mar to 3 Dec", "2026-03-13", "2026-12-04"), ("JMIC 10 to 16 Dec", "2026-12-10", "2026-12-17")):
        x = war[(war.t >= lo) & (war.t < hi)]; D[n] = dict(n=len(x), radar=pooled(x, k), ci=ratio_ci(cal, x, share, n=1000)["flow_ci"] if len(x) > 15 else None, ais=float(a[lo:pd.Timestamp(hi) - pd.Timedelta(days=1)].mean()))
    # absolute level if ships sail at 12 knots
    D["before the war at 12 knots"] = {z: float((one(cal, z).N.mean() - k[z][1]) / (km / 12 / 1.852 / 24)) for z, km in (("ZE", 40.1), ("ZW", 26.4))}
    D["since the war at 12 knots"] = {z: float((one(war, z).N.mean() - k[z][1]) / (km / 12 / 1.852 / 24)) for z, km in (("ZE", 40.1), ("ZW", 26.4))}
    # power
    ci = json.loads((OUT / "results.json").read_text())["war"]["ratio_ci"]; se = np.log(ci[1] / ci[0]) / 3.92; wk = (pd.Timestamp("2026-12-20") - pd.Timestamp("2026-03-01")).days // 7
    D["power"] = dict(blocks_calib=len(set(blocks(cal))), blocks_valid=len(set(blocks(val))), blocks_war=len(set(blocks(war))), detectable_ratio=float(np.exp(2.8 * se)), weeks=wk, detectable_correlation=float(np.tanh(2.8 / np.sqrt(wk - 3))))
    x = war.assign(off_lane=war.off); D["off lane mean"] = {p: d.groupby("zone").off.mean().to_dict() for p, d in (("calib", cal), ("valid", val), ("war", war))}
    (OUT / "diagnostics.json").write_text(json.dumps(D, indent=1, default=float)); return D

if __name__ == "__main__":
    for k, v in main().items(): print(k, json.dumps(json.loads(json.dumps(v, default=float), parse_float=lambda x: round(float(x), 3))))
