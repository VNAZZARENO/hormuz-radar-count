"""Hulls seen by Sentinel-2 (10 m, clear sky) on the days of a radar pass, used to calibrate radar length and to check detections."""
import numpy as np, pandas as pd, rasterio
from scipy.ndimage import label, find_objects, median_filter, binary_dilation, distance_transform_edt
from config import *
from data.stac import search, href, passes
from data.read import TO, BACK

COLL = "sentinel-2-l2a"

def read(it, asset, box10):
    x0, y0, x1, y1 = box10
    with rasterio.open(href(it, asset, COLL)) as d:
        assert d.crs.to_epsg() == EPSG
        w = rasterio.windows.from_bounds(x0, y0, x1, y1, d.transform)
        r = d.res[0]
        return d.read(1, window=w, boundless=True, fill_value=0, out_shape=(round((y1 - y0) / 10), round((x1 - x0) / 10))).astype(np.float32)

def hulls(it, bb):
    """Bright compact objects on the water. Returns lon, lat, length, width in metres."""
    x, y = TO.transform([bb[0], bb[0], bb[2], bb[2]], [bb[1], bb[3], bb[1], bb[3]])
    b = (np.floor(min(x) / 10) * 10, np.floor(min(y) / 10) * 10, np.ceil(max(x) / 10) * 10, np.ceil(max(y) / 10) * 10)
    red, nir = read(it, "B04", b), read(it, "B08", b); scl = read(it, "SCL", b)
    seen = red > 0
    # cloud and land: large connected areas of non-water classes
    bad = np.isin(scl, (3, 8, 9, 10)); lab, n = label(bad); s = np.bincount(lab.ravel()); s[0] = 0; bad = binary_dilation((s > 2500)[lab], iterations=15)
    a = red + nir; k = 40; H, W = a.shape; h, w = H // k, W // k
    med = np.median(a[:h * k, :w * k].reshape(h, k, w, k), axis=(1, 3)); med = median_filter(med, 5)
    base = np.kron(med, np.ones((k, k), np.float32)); a, seen, bad = a[:h * k, :w * k], seen[:h * k, :w * k], bad[:h * k, :w * k]
    e = a - base  # contrast in units of the local sea noise: waves and glint stay below
    mad = median_filter(np.median(abs(e).reshape(h, k, w, k), axis=(1, 3)), 5); sig = np.kron(np.maximum(1.48 * mad, 40), np.ones((k, k), np.float32))
    lab, n = label((e > 500) & (e > 6 * sig), structure=np.ones((3, 3))); out = []
    for i, sl in enumerate(find_objects(lab), 1):
        m = lab[sl] == i
        if not 6 <= m.sum() <= 1200 or bad[sl][m].any(): continue
        v = e[sl]; q = np.percentile(v[m], 90); m &= v > max(500, .35 * q)  # half-contrast edge of the hull
        yy, xx = np.nonzero(m)
        if len(yy) < 5: continue
        dy, dx = yy - yy.mean(), xx - xx.mean(); val, vec = np.linalg.eigh(np.cov(np.stack([dx, dy])) + np.eye(2) / 12); u, t = vec[:, 1], vec[:, 0]
        L, B = (np.ptp(dx * u[0] + dy * u[1]) + 1) * 10, (np.ptp(dx * t[0] + dy * t[1]) + 1) * 10
        out.append((b[0] + (sl[1].start + xx.mean() + .5) * 10, b[3] - (sl[0].start + yy.mean() + .5) * 10, L, B, q))
    d = pd.DataFrame(out, columns=["x", "y", "L", "B", "q"]); d["lon"], d["lat"] = BACK.transform(d.x, d.y)
    return d, float((seen & ~bad).mean())

def days(zone="F", start=None, end=None, cloud=10, orbit=93):
    """Same-day pairs: one radar pass and one clear optical image."""
    b = BANDS[zone]; bb = (b["lon"][0], b["lat"][0], b["lon"][1], b["lat"][1])
    P = {p["date"]: p for p in passes() if p["region"] == b["region"] and p["orbit"] == orbit}
    res = {}
    for it in search(COLL, bb, f"{start or START}/{end or END}", {"eo:cloud_cover": {"lt": cloud}}):
        d = it["properties"]["datetime"][:10]
        if d in P: res.setdefault(d, []).append(it)
    return bb, P, res

if __name__ == "__main__":
    bb, P, R = days()
    for d in sorted(R): print(d, [(i["id"][-40:], round(i["properties"]["eo:cloud_cover"], 1), i["properties"]["datetime"][11:16]) for i in R[d]])
