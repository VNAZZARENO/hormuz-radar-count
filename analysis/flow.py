"""Little's law: ships present = flow x crossing time. Calibrated on AIS before the war, read afterwards."""
import numpy as np, pandas as pd
from config import *
from data.portwatch import load as portwatch

def calibrate(N, A, b):
    """Crossing time in days that makes the radar count match the AIS flow A (ships a day) on average."""
    return (np.mean(N) - b) / np.mean(A)

def read_flow(N, T, b):
    return (np.mean(N) - b) / T

def ais_at(t, s):
    """AIS transits a day around the image: the UTC day of an afternoon pass, the two days around a 02 h pass."""
    d = t.dt.normalize(); h = t.dt.hour
    same, prev = s.reindex(d).values, s.reindex(d - pd.Timedelta(days=1)).values
    return np.where(h < 6, (same + prev) / 2, same)

def counts(P, c, zones, lmin=MIN_LEN, still=False, lcol="L"):
    """Moving large ships per pass and zone, plus the AIS flow of the same day."""
    a = portwatch().n_total; out = []
    for z, d in zones.items():
        p = P[P.region == d["region"]]; s = p[f"seen_{z}"]; p = p[s > .9]
        k = c[(c.region == d["region"]) & c[f"in_{z}"] & ~c.fixed & (c[lcol] >= lmin)]
        if not still: k = k[~k.still]
        n = k.groupby("pid").size().reindex(p.index).fillna(0)
        off = k[k[f"off_{z}"]].groupby("pid").size().reindex(p.index).fillna(0)
        out.append(pd.DataFrame(dict(zone=z, t=p.t, orbit=p.orbit, sat=p.sat, N=n / p[f"seen_{z}"], off=off, ais=ais_at(p.t, a), sea=p[f"vv_{z}"])))
    r = pd.concat(out); return r[r.ais.notna()]

def period(r, name):
    a, b = PERIODS[name]; return r[(r.t >= a) & (r.t < pd.Timestamp(b) + pd.Timedelta(days=1))]

def fit(r, share):
    """Per zone: background and crossing time. share: zone area over off-lane area, turns the off-lane count into a background."""
    out = {}
    for z, g in r.groupby("zone"):
        b = g.off.mean() * share[z]; out[z] = (calibrate(g.N, g.ais, b), b)
    return out

def pooled(r, cal):
    """Flow from all zones together: total ships above background over total crossing time."""
    num = den = 0
    for z, g in r.groupby("zone"): num += g.N.mean() - cal[z][1]; den += cal[z][0]
    return num / den

def blocks(r, days=12):
    return ((r.t - pd.Timestamp("2024-01-01")).dt.days // days).values

def resample(r, rng, days=12):
    b = blocks(r, days); u = np.unique(b); idx = {k: np.flatnonzero(b == k) for k in u}
    return r.iloc[np.concatenate([idx[k] for k in rng.choice(u, len(u))])]

def ratio_ci(cal_r, read_r, share, n=4000, seed=1, days=12):
    """Radar flow over AIS flow on the read period, calibration and reading resampled together in 12-day blocks."""
    rng = np.random.default_rng(seed); out = []
    for _ in range(n):
        a, w = resample(cal_r, rng, days), resample(read_r, rng, days)
        if a.zone.nunique() < cal_r.zone.nunique() or w.zone.nunique() < read_r.zone.nunique(): continue
        f = pooled(w, fit(a, share)); out.append((f, w.groupby("zone").ais.mean().mean()))
    o = np.array(out); q = lambda v: np.percentile(v, [2.5, 97.5]).round(3).tolist()
    return dict(flow_ci=q(o[:, 0]), ratio_ci=q(o[:, 0] / o[:, 1]))
