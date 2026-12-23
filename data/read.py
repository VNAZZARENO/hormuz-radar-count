"""Read a region of one pass at 20 m, both polarisations, slices merged, on a fixed UTM grid."""
import os
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", GDAL_HTTP_MULTIPLEX="YES",
                  GDAL_HTTP_MAX_RETRY="6", GDAL_HTTP_RETRY_DELAY="3", GDAL_HTTP_TIMEOUT="60", GDAL_HTTP_LOW_SPEED_TIME="20", GDAL_HTTP_LOW_SPEED_LIMIT="1000", GDAL_CACHEMAX="128", CPL_VSIL_CURL_CACHE_SIZE="16000000")
import numpy as np, rasterio
from rasterio.windows import Window
from rasterio.enums import Resampling
from pyproj import Transformer
from config import *
from data.stac import href

TO = Transformer.from_crs(4326, EPSG, always_xy=True)
BACK = Transformer.from_crs(EPSG, 4326, always_xy=True)

def grid(bb):
    """x0, y1 (top left, metres) and shape of the 20 m grid that holds a lon/lat box."""
    x, y = TO.transform([bb[0], bb[0], bb[2], bb[2]], [bb[1], bb[3], bb[1], bb[3]])
    x0, x1 = np.floor(min(x) / PX) * PX, np.ceil(max(x) / PX) * PX
    y0, y1 = np.floor(min(y) / PX) * PX, np.ceil(max(y) / PX) * PX
    return x0, y1, int((y1 - y0) / PX), int((x1 - x0) / PX)

def read_box(url, g, resampling=Resampling.average):
    """Window aligned on the 20 m grid, zero outside the image."""
    x0, y1, H, W = g
    out = np.zeros((H, W), np.float32)
    with rasterio.open(url) as d:
        assert d.crs.to_epsg() == EPSG, d.crs
        b = d.bounds
        c0, r0 = max(0, int(np.ceil((b.left - x0) / PX))), max(0, int(np.ceil((y1 - b.top) / PX)))
        c1, r1 = min(W, int((b.right - x0) / PX)), min(H, int((y1 - b.bottom) / PX))
        if c1 <= c0 or r1 <= r0: return out
        win = Window((x0 + c0 * PX - b.left) / 10, (b.top - (y1 - r0 * PX)) / 10, (c1 - c0) * PX / 10, (r1 - r0) * PX / 10)
        a = d.read(1, window=win, out_shape=(r1 - r0, c1 - c0), resampling=resampling)
        a[~np.isfinite(a) | (a <= 0)] = 0
        out[r0:r1, c0:c1] = a
    return out

def read_pass(p, bb=None, pols=("vv", "vh")):
    g = grid(bb or REGIONS[p["region"]]); res = {}
    for pol in pols:
        m = np.zeros(g[2:], np.float32)
        for it in p["items"]:
            a = read_box(href(it, pol, "sentinel-1-rtc"), g)
            np.copyto(m, a, where=m == 0)
        res[pol] = m
    return res, g
