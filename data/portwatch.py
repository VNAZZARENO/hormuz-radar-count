"""Daily transits by strait, IMF PortWatch (public ArcGIS table)."""
import requests, pandas as pd
from config import *

def fetch(name):
    rows, off = [], 0
    while True:
        r = requests.get(PORTWATCH, params=dict(where=f"portname='{name}'", outFields="*", orderByFields="date", f="json",
                         resultOffset=off, resultRecordCount=1000), headers=UA, timeout=90); r.raise_for_status()
        a = [x["attributes"] for x in r.json()["features"]]
        rows += a; off += len(a)
        if len(a) < 1000: break
    d = pd.DataFrame(rows)
    d["date"] = pd.to_datetime(d.date, unit="ms") if pd.api.types.is_numeric_dtype(d.date) else pd.to_datetime(d.date)
    return d.sort_values("date").drop_duplicates("date")

def main():
    for n, f in (("Strait of Hormuz", "hormuz"), ("Bab el-Mandeb Strait", "bab")):
        d = fetch(n); d.to_csv(DB / f"portwatch_{f}.csv", index=False)
        print(n, len(d), d.date.min(), d.date.max(), list(d.columns))

def load(f="hormuz"):
    return pd.read_csv(DB / f"portwatch_{f}.csv", parse_dates=["date"]).set_index("date")

if __name__ == "__main__":
    main(); d = load()
    print(d.groupby(d.index.strftime("%Y-%m"))[["n_total", "n_tanker", "n_cargo"]].mean().round(1).loc["2024-01":].T.to_string())
    print(d.n_total.loc["2025-06"].tolist(), d.n_total.loc["2026-02-20":"2026-03-10"].tolist())
