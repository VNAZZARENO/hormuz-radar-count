"""Assemble visualization/index.html: pictures, ships, curves, fonts and text, all inline."""
import base64, io, json
import numpy as np, pandas as pd
from PIL import Image
from config import *
from data.fetch_views import X0, Y1, SIDE, chosen
from data.land import build as land_mask
from data.portwatch import load as portwatch
from data.read import TO, grid
from visualization.words import words

SRC = VIZ / "src"
b64 = lambda b: base64.b64encode(b).decode()
frac = lambda x, y: ((np.asarray(x) - X0) / SIDE, (Y1 - np.asarray(y)) / SIDE)

def views(c, a):
    out = []
    for pid in chosen():
        f = DB / "views" / f"{pid}.webp"
        if not f.exists(): continue
        g = c[(c.pid == pid) & (c.L >= MIN_LEN) & ~c.fixed]; u, v = frac(g.x, g.y); k = (u > .004) & (u < .996) & (v > .004) & (v < .996); g, u, v = g[k], u[k], v[k]
        o = np.argsort(-v); d = pd.Timestamp(pid.split("_")[1])
        out.append(dict(id=pid, t=str(d.date()), s=b64(f.read_bytes()), ais=int(a[d]) if d in a.index else None, ships=[[round(float(u[i]), 4), round(float(v[i]), 4), round(float(g.L.iloc[i])), int(g.still.iloc[i])] for i in o]))
    return out

def density(P, c):
    """Moving ships from the same number of passes on each side of 1 March 2026."""
    p = P[(P.region == "E") & (P.cover > .95)]; w = p[p.date >= "2026-03-01"]; b = p[p.date < "2026-02-28"].sort_values("t").tail(len(w)); n = min(len(w), len(b)); out = dict(n=n, first=str(b.t.min().date()))
    for k, q in (("before", b), ("after", w)):
        g = c[c.pid.isin(q.index) & (c.L >= MIN_LEN) & ~c.fixed & ~c.still]; u, v = frac(g.x, g.y); m = (u > 0) & (u < 1) & (v > 0) & (v < 1)
        out[k] = b64((np.c_[u[m], v[m]] * 65535).astype("<u2").tobytes()); out["n_" + k] = int(m.sum())
    return out

def land():
    m = land_mask("E"); x0, y1, H, W = grid(REGIONS["E"]); r, c = int((y1 - Y1) / PX), int((X0 - x0) / PX); n = int(SIDE / PX)
    m = m[r:r + n, c:c + n]; q = m[: n // 6 * 6, : n // 6 * 6].reshape(n // 6, 6, n // 6, 6).mean((1, 3)); im = np.zeros((*q.shape, 4), np.uint8); im[..., :3] = (35, 42, 60); im[..., 3] = q * 255
    b = io.BytesIO(); Image.fromarray(im).save(b, "PNG", optimize=True); return b64(b.getvalue())

def main():
    R = json.loads((OUT / "results.json").read_text()); hc = json.loads((OUT / "handcheck.json").read_text()); M = pd.read_csv(OUT / "monthly.csv")
    P, c = pd.read_parquet(DB / "passes.parquet"), pd.read_parquet(DB / "ships.parquet"); a = portwatch().n_total; F = pd.read_parquet(DB / "fujairah.parquet").sort_values("t")
    V = views(c, a); nm = [sum(1 for s in v["ships"] if not s[3]) for v in V]; dens = density(P, c); txt = words(R, hc, M, dens)
    # the two pictures of the clip: the ones closest to the median count of their period, chosen by rule
    def typical(k): i = [j for j, v in enumerate(V) if k(v["t"])]; m = np.median([nm[j] for j in i]); return min(i, key=lambda j: (abs(nm[j] - m), -j))
    before, after = typical(lambda t: "2025-07-01" <= t < "2026-02-28"), typical(lambda t: t >= "2026-07-15")
    pl = [["Iran", *frac(*TO.transform(57.02, 26.70)), "center"], ["Oman", *frac(*TO.transform(56.30, 26.19)), "center"], ["Larak", *frac(*TO.transform(56.375, 26.853)), "center"]]
    data = dict(views=V, side=SIDE, places=[[n, round(float(x), 3), round(float(y), 3), al] for n, x, y, al in pl], before=before, after=after, dens=dens, land=land(), txt=txt["js"], ztop=txt["ztop"],
                months=[dict(m=r.month, radar=round(r.radar, 2), lo=round(r.lo, 2), hi=round(r.hi, 2), ais=round(r.ais, 2)) for r in M.itertuples()],
                fuj=[[int(t.value // 10**6) if t.unit == "ns" else int(t.timestamp() * 1000), int(n)] for t, n in zip(F.t, F.n)], ftop=int(np.ceil(F.n.max() / 50) * 50))
    font = "".join(f"@font-face{{font-family:Inter;font-weight:{w};font-display:block;src:url(data:font/woff2;base64,{b64((VIZ / 'fonts' / f'inter-{n}.woff2').read_bytes())}) format('woff2')}}" for n, w in (("Regular", 400), ("Medium", 500), ("SemiBold", 600)))
    body = (SRC / "body.html").read_text(); q = json.loads((DB / "proof.json").read_text())
    svg = "".join(f'<rect x="{x * 1000 - 20:.0f}" y="{y * 1000 - 20:.0f}" width="40" height="40"/>' for x, y, _ in q["ships"])
    txt["text"]["proof"] = f'<div class="pic"><img alt="Optical satellite picture of the anchorage with each radar detection boxed" src="data:image/webp;base64,{b64((DB / "proof.webp").read_bytes())}"><svg viewBox="0 0 1000 1000" aria-hidden="true" fill="none" stroke="#4ea1ff" stroke-width="2.5">{svg}</svg></div>'
    for k, v in txt["text"].items(): body = body.replace("{{" + k + "}}", str(v))
    assert "{{" not in body, body[body.index("{{"):][:40]
    page = (SRC / "template.html").read_text().replace("<!--BODY-->", body).replace("/*FONTS*/", font).replace("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("</", "<\\/")).replace("/*APP*/", (SRC / "app.js").read_text())
    (VIZ / "index.html").write_text(page); print("views", len(V), "clip", V[before]["t"], nm[before], V[after]["t"], nm[after], round(len(page) / 1e6, 2), "MB")

if __name__ == "__main__": main()
