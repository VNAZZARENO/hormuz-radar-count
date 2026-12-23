"""Anonymous Planetary Computer catalogue, access tokens and pass table."""
import json, time
import requests
import pandas as pd
from shapely.geometry import shape, box
from shapely.ops import unary_union
from config import *

_tok = {}

def token(coll):
    t, exp = _tok.get(coll, (None, 0))
    if time.time() > exp:
        r = requests.get(SAS + coll, headers=UA, timeout=60); r.raise_for_status()
        t = r.json()["token"]; _tok[coll] = (t, time.time() + 1200)
    return t

def href(item, asset, coll):
    return "/vsicurl/" + item["assets"][asset]["href"] + "?" + token(coll)

def search(coll, bbox, dt, query=None):
    body = {"collections": [coll], "bbox": list(bbox), "datetime": dt, "limit": 250}
    if query: body["query"] = query
    url, out = STAC, []
    while True:
        r = requests.post(url, json=body, headers=UA, timeout=120); r.raise_for_status(); r = r.json()
        out += r["features"]
        nxt = [l for l in r.get("links", []) if l["rel"] == "next"]
        if not nxt or not r["features"]: return out
        body, url = nxt[0].get("body", body), nxt[0]["href"]

def passes():
    """One row per satellite pass over a region, with the slices that make it up."""
    f = DB / "passes.json"
    if f.exists(): return json.loads(f.read_text())
    rows = []
    for reg, bb in REGIONS.items():
        items = {i["id"]: i for i in search("sentinel-1-rtc", bb, f"{START}/{END}")}
        groups = {}
        for i in items.values():
            p = i["properties"]
            if p["sat:relative_orbit"] not in ORBITS[reg]: continue
            groups.setdefault((p["datetime"][:10], p["sat:relative_orbit"], p["platform"][-2:].upper()), []).append(i)
        B = box(*bb)
        for (d, o, s), g in sorted(groups.items()):
            u = unary_union([shape(i["geometry"]) for i in g])
            rows.append(dict(id=f"{reg}_{d}_{o}_{s}", region=reg, date=d, orbit=o, sat=s,
                             time=min(i["properties"]["datetime"] for i in g), cover=u.intersection(B).area / B.area,
                             items=[dict(id=i["id"], assets={k: {"href": i["assets"][k]["href"]} for k in ("vv", "vh")
                                                             if k in i["assets"]}) for i in g]))
    f.write_text(json.dumps(rows)); return rows

if __name__ == "__main__":
    P = pd.DataFrame(passes())
    print(P.groupby(["region", "orbit", "sat"]).agg(n=("id", "size"), cover=("cover", "median"), low=("cover", "min")))
    for r in "EW":
        t = pd.to_datetime(P[P.region == r].time, format="ISO8601").sort_values().diff().dt.total_seconds() / 86400
        print(r, t.describe().round(2).to_dict(), t.round(1).value_counts().head(8).to_dict())
    print(P[P.cover < .8][["id", "cover"]].to_string())
