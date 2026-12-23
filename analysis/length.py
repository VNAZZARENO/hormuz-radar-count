"""Radar length against optical length for ships at anchor seen on the same day by both satellites (calibration dates only)."""
import json, sys
import numpy as np, pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from config import *
from data.s2 import days, hulls
from data.read import TO

def pair(rad, opt, tol=150):
    X = np.c_[TO.transform(rad.lon.values, rad.lat.values)]; Y = opt[["x", "y"]].values
    D = cdist(X, Y); i, j = linear_sum_assignment(np.minimum(D, 1e4)); k = D[i, j] < tol
    return i[k], j[k], D[i[k], j[k]]

def optical(d, items, bb):
    f = DB / "s2" / f"{d}.parquet"; f.parent.mkdir(exist_ok=True)
    if not f.exists():
        o = pd.concat([hulls(it, bb)[0] for it in items]); o["t"] = items[0]["properties"]["datetime"]
        X = o[["x", "y"]].values; D = cdist(X, X); np.fill_diagonal(D, 1e9); o = o[~((D < 100) & (np.arange(len(o))[None] < np.arange(len(o))[:, None])).any(1)]  # tile overlap
        o.to_parquet(f)
    return pd.read_parquet(f)

def radar(pid, bb, vh=25):
    r = pd.read_parquet(DB / "cand" / f"{pid}.parquet")
    return r[(r.lon.between(bb[0], bb[2])) & (r.lat.between(bb[1], bb[3])) & (r.pvh > vh)].reset_index(drop=True)

if __name__ == "__main__":
    bb, P, R = days(end=sys.argv[1] if len(sys.argv) > 1 else PERIODS["calib"][1]); out = []
    for d, items in R.items():
        o = optical(d, items, bb); f = DB / "cand" / (P[d]["id"] + ".parquet")
        print(d, len(o), (o.L >= 100).sum())
        if not f.exists(): continue
        r = radar(P[d]["id"], bb); i, j, dist = pair(r, o)
        out.append(pd.DataFrame(dict(d=d, dist=dist, L=o.L.values[j], B=o.B.values[j], r02=r.length.values[i], r05=r.l05.values[i], r10=r.l10.values[i], w=r.width.values[i], pvh=r.pvh.values[i], pvv=r.pvv.values[i], heading=r.heading.values[i])))
        print("  radar", len(r), "matched", len(i), "radar>=160 unmatched", ((r.length >= 160) & ~r.index.isin(i)).sum(), "optical>=100 unmatched", ((o.L.values >= 100) & ~np.isin(np.arange(len(o)), j)).sum())
    m = pd.concat(out); m.to_parquet(DB / "length_pairs.parquet"); m = m[m.L.between(60, 420)]
    for c in ("r02", "r05", "r10"):
        A = np.c_[np.ones(len(m)), m[c]]; b = np.linalg.lstsq(A, m.L, rcond=None)[0]
        for _ in range(20): w = 1 / np.maximum(1, abs(m.L.values - A @ b) / 25); b = np.linalg.lstsq(A * np.sqrt(w)[:, None], m.L.values * np.sqrt(w), rcond=None)[0]
        e = m.L - A @ b; print(c, len(m), b.round(3), "corr", round(np.corrcoef(m[c], m.L)[0, 1], 3), "MAD", round(np.median(abs(e)), 1), "sd", round(e.std(), 1))
        if c == "r02": (DB / "length.json").write_text(json.dumps(dict(col="length", a=round(b[0], 3), b=round(b[1], 3), n=len(m), corr=round(np.corrcoef(m[c], m.L)[0, 1], 3), mad=round(np.median(abs(e)), 1), sd=round(e.std(), 1), dates=sorted(m.d.unique()))))
    print(m.L.describe().round(0).to_dict())
