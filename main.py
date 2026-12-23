"""Hormuz Radar Count. Usage: python3 main.py init | fetch | analyze | viz | clip | report | all"""
import subprocess, sys
from config import DB, OUT, RAW

def run(*a): subprocess.run([sys.executable, *a], check=True)

def init():
    for d in (DB, OUT, RAW): d.mkdir(parents=True, exist_ok=True)

def fetch():
    from data import portwatch, stac, land
    from analysis import handcheck
    portwatch.main(); stac.passes(); [land.build(r) for r in "EW"]; handcheck.draw()
    run("-W", "ignore", "-m", "analysis.extract")  # one pass at a time, restarts itself to free memory
    run("-m", "analysis.length")                   # radar length against optical length

def analyze():
    from analysis import zones, run as results, handcheck, diag
    zones.main(); results.main(); handcheck.score(); handcheck.by_eye(); diag.main()

def viz():
    from data import fetch_views, fetch_proof
    from visualization import build
    fetch_views.main()
    if not (DB / "proof.json").exists(): fetch_proof.main()
    build.main()

def clip():
    from visualization import render; render.main()

def report():
    import json
    R = json.loads((OUT / "results.json").read_text()); w = R["war"]
    print(f"radar {w['flow']:.1f} a day {w['flow_ci']}, AIS {w['ais']:.1f}, ratio {w['ratio']:.2f} {w['ratio_ci']}, before the war {R['valid']['ratio']:.2f} {R['valid']['ratio_ci']}")

if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "report"; init()
    for f in ([fetch, analyze, viz, clip, report] if c == "all" else [globals()[c]]): f()
