# Hormuz Radar Count

<p align="center"><a href="output/clip.mp4"><img src="output/clip.gif" width="640" alt="Large ships seen by radar in the Strait of Hormuz, against the count from their own signals"></a></p>

How many large ships really cross the Strait of Hormuz when the public daily count relies on signals the ships emit themselves?
Sentinel-1 radar images, taken by day and night and through cloud, are used to count hulls, and the count is set against the
AIS-based transit calls of IMF PortWatch from January 2024 to December 2026.

## Result

**KILL under the rules set in advance.** Two of the five tests were missed, so the radar count is unproven as a level of ships a day.

| Test | Required | Obtained | |
|---|---|---|---|
| K1 blind hand check, ships of 100 m and more | precision 0.85, recall 0.80 | 1.00 and 1.00 (0.67 precision if small or doubtful marks are refused) | met |
| K2 implied speed on each side | 9 to 16 knots | 7.0 east, 7.9 west | missed |
| K3 radar over AIS, July 2025 to February 2026 | 0.85 to 1.15 | 1.19 (1.03 to 1.37) | missed |
| K4 agreement of the two sides since March 2026 | within 1.5 | 1.36 (0.8 to 9.9) | met |
| K5 low end of radar over AIS since March 2026 | above 1.25 | 2.28 | met |

What stands on its own: since March 2026 radar gives 3.3 times the AIS count (2.3 to 4.7), or 20 large ships a day (14 to 26) against
6.0. Ships seen in the average eastern image fell by 75% while AIS fell by 92%, a comparison that needs no model. The western side is
weak: doubling the allowance for local traffic brings the pooled ratio to 1.1. The blind reading was made once, by the AI model that also
wrote the detector; a human reading is still to be done.

## Method

1. 527 Sentinel-1 passes over the strait, January 2024 to December 2026, read at 20 m (VV and VH). Two orbits see the eastern
   approach whole and two others see the western approach, so the two counts come from different images.
2. Bright-target detector led by the VH channel, adaptive to the local sea. Azimuth ghosts, fixed platforms and ships at rest are
   removed. Radar length is calibrated on 378 anchored ships seen the same day by Sentinel-2. Main size: 100 m and more.
3. Little's law turns ships present in a zone into ships a day. The crossing time of each zone is fitted on PortWatch from January
   2024 to May 2025, then frozen.
4. Check before the war: July 2025 to February 2026. Reading: March 2026 onwards.
5. Intervals: 12-day block bootstrap, calibration and reading resampled together.

The plan and its pass marks were written before any image was downloaded (`initial_plan.md`). Every change is dated in `CHANGELOG.md`.

## Run

```
source .venv/bin/activate && python3 main.py all
```

Steps: `init`, `fetch` (about 2 GB streamed, resumes where it stopped), `analyze`, `viz`, `clip`, `report`. Tests: `python3 -m pytest -q`.

## Files

| Path | Content |
|---|---|
| `config.py` | zones, dates, thresholds |
| `data/` | catalogue, windowed image reading, land mask, PortWatch, Sentinel-2 |
| `analysis/detect.py`, `extract.py` | detector, one pass at a time, cached in `db/` |
| `analysis/tracks.py`, `flow.py`, `run.py` | ghosts, fixed objects, ships at rest, Little's law, intervals, variants |
| `analysis/handcheck.py`, `eye.json` | blind reading of 24 images, frozen before scoring |
| `output/results.json`, `monthly.csv`, `handcheck.json`, `by_eye.json` | every figure quoted |
| `visualization/index.html`, `output/clip.mp4`, `output/poster.png` | page, clip, still |

## Sources

- IMF PortWatch, daily chokepoint transit calls (AIS), read on 23 December 2026.
- Copernicus Sentinel-1 RTC and Sentinel-2 L2A, through Microsoft Planetary Computer, anonymous access.
- ESA WorldCover 2021 for the land mask.
- Press and agency sources for the events and for outside counts are listed in the page.

## Published files

Code, tests, results, clip and poster. The interactive page is `visualization/index.html`: download it and open it in a browser.

---

One of fifteen projects on public data. The others: [vincent.nazzareno.fr](https://vincent.nazzareno.fr/en/#numbers).
