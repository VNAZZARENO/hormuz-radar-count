"""Ordered-statistic CFAR ship detector on two polarisations, and radar length by principal axis."""
import numpy as np, numba as nb
from scipy.ndimage import label, binary_dilation, find_objects, distance_transform_edt
from config import PX

BLOCK = 48            # 960 m background cells
GROW, SEED = 5.0, 10.0  # on s = VH contrast + VV contrast / 10; kept wide, the final cut on VH contrast is made when counting
LAND_M = 300.0

def sea_mask(land):
    return distance_transform_edt(~land) * PX > LAND_M

@nb.njit(parallel=True, cache=True)
def _cells(a, ok):
    """Median of the valid sea pixels in each cell, one pixel in two along both axes."""
    H, W = a.shape; h, w = -(-H // BLOCK), -(-W // BLOCK)
    m = np.full((h, w), np.nan, np.float32)
    for i in nb.prange(h):
        buf = np.empty((BLOCK // 2 + 1) ** 2, np.float32)
        for j in range(w):
            n = 0
            for r in range(i * BLOCK, min(H, (i + 1) * BLOCK), 2):
                for c in range(j * BLOCK, min(W, (j + 1) * BLOCK), 2):
                    if ok[r, c]: buf[n] = a[r, c]; n += 1
            if n > 40: m[i, j] = np.median(buf[:n])
    return m

@nb.njit(parallel=True, cache=True)
def _contrast(a, ok, m):
    """Pixel over background, the background being bilinear between cell centres."""
    H, W = a.shape; h, w = m.shape; o = np.zeros((H, W), np.float32)
    for r in nb.prange(H):
        y = min(max((r + .5) / BLOCK - .5, 0), h - 1); y0 = min(int(y), h - 2); fy = y - y0
        for c in range(W):
            if not ok[r, c]: continue
            x = min(max((c + .5) / BLOCK - .5, 0), w - 1); x0 = min(int(x), w - 2); fx = x - x0
            b = (m[y0, x0] * (1 - fy) + m[y0 + 1, x0] * fy) * (1 - fx) + (m[y0, x0 + 1] * (1 - fy) + m[y0 + 1, x0 + 1] * fy) * fx
            o[r, c] = a[r, c] / b
    return o

def background(a, ok):
    """Cell medians, holes filled by the nearest cell, smoothed by a 3x3 median. A median ignores the ships themselves."""
    m = _cells(a, ok); g = np.isfinite(m)
    if not g.any(): return None
    i = distance_transform_edt(~g, return_distances=False, return_indices=True); m = m[tuple(i)]
    h, w = m.shape; q = np.pad(m, 1, mode="edge")
    return np.median(np.stack([q[1 + i:h + 1 + i, 1 + j:w + 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)]), 0).astype(np.float32)

def axis(y, x, w):
    """Length, width (m) and heading (deg from north, 0 to 180) of a blob from its weighted principal axis."""
    cy, cx = np.average(y, weights=w), np.average(x, weights=w)
    dy, dx = y - cy, x - cx
    C = np.array([[np.average(dx * dx, weights=w), np.average(dx * dy, weights=w)], [0, np.average(dy * dy, weights=w)]]); C[1, 0] = C[0, 1]
    val, vec = np.linalg.eigh(C + np.eye(2) / 12)
    u, v = vec[:, 1], vec[:, 0]
    a, b = dx * u[0] + dy * u[1], dx * v[0] + dy * v[1]
    return cy, cx, (np.ptp(a) + 1) * PX, (np.ptp(b) + 1) * PX, np.degrees(np.arctan2(u[0], -u[1])) % 180

COLS = "row col length width heading l05 l10 npx peak pvv pvh energy bvv bvh".split()

def detect(vv, vh, sea):
    """Candidates (rows of COLS), sea seen, block backgrounds. vv, vh: linear intensity, 0 outside the image."""
    ok = sea & (vv > 0) & (vh > 0)
    mv, mh = background(vv, ok), background(vh, ok)
    if mv is None: return [], ok, None
    rv, rh = _contrast(vv, ok, mv), _contrast(vh, ok, mh)
    s = rh + rv / 10
    fg = s > GROW
    lab, n = label(binary_dilation(fg, np.ones((3, 3))), structure=np.ones((3, 3)))  # joins parts of one hull up to 40 m apart
    lab[~fg] = 0
    out = []
    for k, sl in enumerate(find_objects(lab), 1):
        if sl is None: continue
        ss = s[sl]; m = (lab[sl] == k)
        pk = ss[m].max()
        if pk < SEED or m.sum() < 2: continue
        y, x = np.nonzero(m); v = ss[y, x]; L = []
        for cut in (.02, .05, .10):  # extent of the blob above a share of its peak: sidelobe arms of bright hulls are dropped
            c = v > max(GROW, cut * pk)
            L.append(axis(y[c], x[c], np.sqrt(v[c])) if c.sum() > 1 else (float(y[v.argmax()]), float(x[v.argmax()]), PX, PX, 0.))
        cy, cx, l, b, ang = L[0]; r, c = cy + sl[0].start, cx + sl[1].start; i, j = int(r) // BLOCK, int(c) // BLOCK
        out.append((r, c, l, b, ang, L[1][2], L[2][2], m.sum(), pk, rv[sl][m].max(), rh[sl][m].max(), v.sum(), mv[i, j], mh[i, j]))
    return out, ok, (mv, mh)
