"""One optical picture of the Fujairah anchorage with the radar detections of the same morning (22 April 2024)."""
import json
import numpy as np, pandas as pd
from PIL import Image
from config import *
from data.s2 import days, read
from data.read import TO
from analysis.length import radar

DAY, CX, CY, HALF = "2024-04-22", 56.50, 25.25, 5000

def main():
    bb, P, R = days(start=DAY, end="2024-04-23"); it = [i for i in R[DAY] if "T40RDN" in i["id"]][0]
    x, y = TO.transform(CX, CY); b = (x // 10 * 10 - HALF, y // 10 * 10 - HALF, x // 10 * 10 + HALF, y // 10 * 10 + HALF)
    a = np.dstack([read(it, k, b) for k in ("B04", "B03", "B02")]) - 1000
    Image.fromarray((np.clip(a / 3200, 0, 1) ** .7 * 255).astype(np.uint8)).save(DB / "proof.webp", quality=80, method=6)
    r = radar(P[DAY]["id"], bb); X, Y = TO.transform(r.lon.values, r.lat.values); k = json.loads((DB / "length.json").read_text())
    q = [[round((u - b[0]) / 2 / HALF, 4), round((b[3] - v) / 2 / HALF, 4), round(k["a"] + k["b"] * l)] for u, v, l in zip(X, Y, r[k["col"]]) if b[0] < u < b[2] and b[1] < v < b[3]]
    (DB / "proof.json").write_text(json.dumps(dict(ships=q, optical=it["properties"]["datetime"], radar=P[DAY]["time"]))); print(len(q))

if __name__ == "__main__": main()
