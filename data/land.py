"""Land mask on the 20 m grids from ESA WorldCover 2021 (class 80 is permanent water, 0 is open sea outside tiles)."""
import numpy as np, rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from scipy.ndimage import label
from config import *
from data.stac import search, href
from data.read import grid

def build(reg):
    f = DB / f"land_{reg}.npz"
    if f.exists(): return np.load(f)["land"]
    bb = REGIONS[reg]; x0, y1, H, W = grid(bb)
    land = np.zeros((H, W), bool)
    for it in search("esa-worldcover", bb, "2021-01-01/2021-12-31"):
        with rasterio.open(href(it, "map", "esa-worldcover")) as d:
            b = d.bounds
            l, bo, r, t = max(b.left, bb[0] - .02), max(b.bottom, bb[1] - .02), min(b.right, bb[2] + .02), min(b.top, bb[3] + .02)
            if r <= l or t <= bo: continue
            w = from_bounds(l, bo, r, t, d.transform).round_offsets().round_lengths()
            a = d.read(1, window=w); tr = d.window_transform(w)
        a = ((a != 80) & (a != 0)).astype(np.uint8)
        o = np.zeros((H, W), np.uint8)
        reproject(a, o, src_transform=tr, src_crs=4326, dst_transform=from_origin(x0, y1, PX, PX), dst_crs=EPSG, resampling=Resampling.max)
        land |= o > 0
    lab, n = label(land); size = np.bincount(lab.ravel()); keep = size >= 12; keep[0] = False  # drop ships mapped as built-up
    land = keep[lab]
    np.savez_compressed(f, land=land); return land

if __name__ == "__main__":
    for r in REGIONS: m = build(r); print(r, m.shape, round(m.mean(), 3))
