import numpy as np, pandas as pd, pytest, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from analysis.detect import detect, axis, COLS
from analysis.tracks import ghosts
from config import PX

def scene(H=480, W=480, seed=0):
    r = np.random.default_rng(seed)  # speckle of a 20 m pixel: gamma with about 12 looks
    return (.01 * r.gamma(12, 1 / 12, (H, W))).astype(np.float32), (.001 * r.gamma(12, 1 / 12, (H, W))).astype(np.float32)

def test_empty_sea_has_no_ship():
    n = 0
    for s in range(6):
        vv, vh = scene(seed=s); out, _, _ = detect(vv, vh, np.ones(vv.shape, bool)); n += sum(o[COLS.index("pvh")] > 25 for o in out)
    assert n == 0

def test_known_hull_is_found_with_its_length_and_heading():
    vv, vh = scene(); a = np.radians(30)  # 240 m by 40 m hull, heading 30 degrees from north
    yy, xx = np.mgrid[:480, :480]; dx, dy = xx - 200, yy - 260
    u, v = dx * np.sin(a) - dy * np.cos(a), dx * np.cos(a) + dy * np.sin(a)
    m = (abs(u) <= 6) & (abs(v) <= 1); vv[m] = 3; vh[m] = .3
    out, _, _ = detect(vv, vh, np.ones(vv.shape, bool)); d = pd.DataFrame(out, columns=COLS); d = d[d.pvh > 25]
    assert len(d) == 1
    assert abs(d.row.iloc[0] - 260) < 1 and abs(d.col.iloc[0] - 200) < 1
    assert abs(d.length.iloc[0] - 240) <= 40 and abs(d.heading.iloc[0] - 30) < 6

def test_ghost_is_removed_and_ship_kept():
    a = np.radians(349.5); s = 4600
    c = pd.DataFrame(dict(pid="p", orbit=57, x=[0., s * np.sin(a), 3000.], y=[0., s * np.cos(a), 0.], pvv=[50000., 300., 300.], pvh=[2000., 30., 40.]))
    assert ghosts(c).tolist() == [False, True, False]

def test_little_law_recovers_a_known_flow():
    from analysis.flow import calibrate, read_flow
    r = np.random.default_rng(3); lam, T, b = 90., 3 / 24, 2.  # ships per day, days, background
    N = r.poisson(lam * T + b, 4000); T_hat = calibrate(N, np.full(4000, lam), b)
    assert abs(T_hat - T) < .003
    assert abs(read_flow(r.poisson(12 * T + b, 4000), T_hat, b) - 12) < 1
