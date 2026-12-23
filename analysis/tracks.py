"""From candidates to ships: ghost echoes, fixed objects, ships at rest, length in metres."""
import json
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from config import *
from data.stac import passes
from data.read import TO

VH_MIN = 25.0                         # VH contrast of a hull over the sea; ghosts and rough sea stay below
GHOST_M, GHOST_TOL = (4200, 5500), 4.0  # along-track distance of azimuth ghosts and angular tolerance (deg)
TRACK = {57: 349.5, 130: 349.5, 93: 190.5, 166: 190.5}  # ground track, degrees from north

def load():
    P = pd.DataFrame([{k: v for k, v in p.items() if k != "items"} for p in passes()]).set_index("id")
    P["t"] = pd.to_datetime(P.time, format="ISO8601").dt.tz_localize(None)
    st = pd.concat([pd.read_parquet(f) for f in sorted((DB / "stat").glob("*.parquet"))]).set_index("pid")
    z = pd.read_parquet(DB / "zones.parquet").set_index("pid"); P = P.join(st.drop(columns=z.columns, errors="ignore"), how="inner").join(z)
    c = pd.concat([pd.read_parquet(f) for f in sorted((DB / "cand").glob("*.parquet"))], ignore_index=True)
    c = c[c.pvh > 8].reset_index(drop=True)
    c["x"], c["y"] = TO.transform(c.lon.values, c.lat.values)
    c = c.join(P[["region", "orbit", "sat", "t", "date"]], on="pid")
    for z, d in {**{"Z" + k: v for k, v in ZONES.items()}, **BANDS}.items():
        c[f"in_{z}"] = (c.region == d["region"]) & c.lon.between(*d["lon"], inclusive="left") & c.lat.between(*d["lat"], inclusive="left")
        c[f"off_{z}"] = c[f"in_{z}"] & OFF[z[-1]](c.lon, c.lat) if z[0] == "Z" else False
    return P, c

def ghosts(c):
    """A faint echo shifted along the track from a much brighter hull in the same pass, almost absent in VH."""
    out = np.zeros(len(c), bool)
    for pid, g in c.groupby("pid"):
        a = np.radians(TRACK[g.orbit.iloc[0]]); ux, uy = np.sin(a), np.cos(a)
        dx, dy = g.x.values[:, None] - g.x.values[None], g.y.values[:, None] - g.y.values[None]
        al, ac = abs(dx * ux + dy * uy), abs(dx * uy - dy * ux)
        near = (al > GHOST_M[0]) & (al < GHOST_M[1]) & (ac < al * np.tan(np.radians(GHOST_TOL)))
        ratio = g.pvv.values[None] / g.pvv.values[:, None]
        out[g.index] = (near & (ratio > 40)).any(1) & (g.pvh.values < 80)
    return out

def fixed(c, P):
    """Share of the other passes with a detection within 100 m."""
    share = np.zeros(len(c))
    for r in c.region.unique():
        g = c[c.region == r]; tr = cKDTree(g[["x", "y"]].values); pid = pd.factorize(g.pid)[0]; n = len(P[P.region == r])
        nb = tr.query_ball_point(g[["x", "y"]].values, FIXED_M)
        share[g.index] = [len(set(pid[i]) - {pid[k]}) / (n - 1) for k, i in enumerate(nb)]
    return share

def still(c):
    """Same place (300 m) in another pass within 8 days, passes less than 6 hours apart excluded."""
    out = np.zeros(len(c), bool)
    for r in c.region.unique():
        g = c[c.region == r]; tr = cKDTree(g[["x", "y"]].values); t = g.t.values.astype("datetime64[s]").astype(float) / 86400
        nb = tr.query_ball_point(g[["x", "y"]].values, STILL_M)
        out[g.index] = [bool(((d := abs(t[i] - t[k])) > .25).any() and (d[d > .25] <= STILL_DAYS).any()) for k, i in enumerate(nb)]
    return out

def ships():
    P, c = load()
    c["ghost"] = ghosts(c); c = c[(c.pvh > VH_MIN) & ~c.ghost].reset_index(drop=True)
    f = DB / "length.json"; k = json.loads(f.read_text()) if f.exists() else None
    if k: c["L"] = k["a"] + k["b"] * c[k["col"]]
    c["fix"] = fixed(c, P); c["fixed"] = c.fix > FIXED_SHARE
    m = ~c.fixed; c["still"] = False; c.loc[m, "still"] = still(c[m].reset_index(drop=True)) if m.any() else False
    return P, c
