"""Zones, dates and thresholds. Zones, periods and the 100 m / 300 m / 8 day / 15 % rules come from initial_plan.md."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW, DB, OUT, VIZ = ROOT / "data/raw", ROOT / "db", ROOT / "output", ROOT / "visualization"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS = "https://planetarycomputer.microsoft.com/api/sas/v1/token/"
PORTWATCH = ("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
             "Daily_Chokepoints_Data/FeatureServer/0/query")
EPSG, PX = 32640, 20.0  # UTM 40N, 20 m pixels (first overview level of the 10 m product)

# image windows read for every pass: lon0, lat0, lon1, lat1
REGIONS = {"E": (56.20, 25.05, 57.35, 26.95), "W": (55.45, 25.60, 56.20, 26.95)}
ORBITS = {"E": (57, 93), "W": (130, 166)}
# zones of the plan, kept as a variant (they hold waiting areas), and the anchorages
BANDS = {"E": dict(region="E", lon=(56.20, 57.35), lat=(25.75, 26.35)),
         "W": dict(region="W", lon=(55.55, 56.05), lat=(25.60, 26.95)),
         "F": dict(region="E", lon=(56.35, 56.75), lat=(25.05, 25.50))}
# counting zones used, set on calibration passes only (CHANGELOG, 11:32): coast to coast, free of anchorages
ZONES = {"E": dict(region="E", lon=(56.50, 57.35), lat=(26.15, 26.50)), "W": dict(region="W", lon=(55.82, 56.06), lat=(26.12, 26.95))}
OFF = {"E": lambda lon, lat: lon > 57.0, "W": lambda lon, lat: lat > 26.62}  # away from the lanes: background
START, END = "2024-01-01", "2026-12-22"
PERIODS = {"calib": ("2024-01-01", "2025-05-31"), "june25": ("2025-06-01", "2025-06-30"),
           "valid": ("2025-07-01", "2026-02-27"), "war": ("2026-03-01", "2026-12-20")}
MIN_LEN = 100.0            # m, main size threshold (variants 70 and 150)
STILL_M, STILL_DAYS = 300.0, 8.0
FIXED_M, FIXED_SHARE = 100.0, 0.15
UA = {"User-Agent": "research-script/1.0"}
