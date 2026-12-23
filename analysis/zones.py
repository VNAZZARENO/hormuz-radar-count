"""Sea area, share seen and sea level of each zone for every pass, from the footprint and the stored previews."""
import numpy as np, pandas as pd
from PIL import Image
from config import *
from data.land import build
from data.read import grid, BACK
from data.stac import passes
from analysis.detect import sea_mask

def masks():
    out = {}
    for r in REGIONS:
        x0, y1, H, W = grid(REGIONS[r]); sea = sea_mask(build(r)); k = 6; h, w = H // k, W // k
        s = sea[:h * k, :w * k].reshape(h, k, w, k).mean((1, 3)) > .5
        X, Y = np.meshgrid(x0 + (np.arange(w) + .5) * k * PX, y1 - (np.arange(h) + .5) * k * PX); lon, lat = BACK.transform(X, Y)
        for z, d in ZONES.items():
            if d["region"] != r: continue
            m = s & (lon >= d["lon"][0]) & (lon < d["lon"][1]) & (lat >= d["lat"][0]) & (lat < d["lat"][1])
            out[z] = dict(region=r, m=m, off=m & OFF[z](lon, lat), area=m.sum() * (k * PX / 1000) ** 2)
    return out

def main():
    M = masks(); rows = []
    for p in passes():
        f = DB / "quick" / (p["id"] + ".webp")
        if not f.exists(): continue
        a = np.asarray(Image.open(f).convert("RGB")); row = dict(pid=p["id"])
        for z, d in M.items():
            if d["region"] != p["region"]: continue
            v = a[..., 0][d["m"]]; ok = (a.max(-1) > 6)[d["m"]]
            row[f"seen_Z{z}"] = ok.mean(); row[f"vv_Z{z}"] = float(np.median(v[ok])) / 255 * 30 - 25 if ok.any() else np.nan
        rows.append(row)
    d = pd.DataFrame(rows); d.to_parquet(DB / "zones.parquet")
    share = {f"Z{z}": float(m["m"].sum() / m["off"].sum()) for z, m in M.items()}
    pd.Series(dict(**{f"area_{z}": m["area"] for z, m in M.items()}, **{f"share_{z}": v for z, v in share.items()})).to_json(DB / "zones.json")
    print(open(DB / "zones.json").read()); print(d.filter(like="seen").describe().round(3))

if __name__ == "__main__": main()
