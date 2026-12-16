# Garmin Activity Dashboard

A Python tool that downloads your recent Garmin activities, extracts metrics from `.fit` files, and displays an interactive multi-panel dashboard — with per-run panel selection. It also has a [morning HRV check](#morning-hrv-and-poincaré-plot): RR-interval metrics, a Poincaré plot and a trend against your own normal range, from a six-minute chest strap recording.

**Medium articles:**

- [Visualise your precise VO₂ Max from Garmin data in Python](https://medium.com/@daniel.lepold/visualise-your-precise-vo%E2%82%82-max-from-garmin-data-in-python-2d76e50e437c): the activity dashboard
- [A free recovery check at home: morning HRV with a Garmin and a chest strap](https://medium.com/@daniel.lepold/a-free-recovery-check-at-home-morning-hrv-with-a-garmin-and-a-chest-strap-e1f4a0a82dd3): the morning HRV check

---

## Features

- Authenticates via Garmin Connect API with **2FA support and token caching** (2FA only needed on first run)
- Downloads `.fit` files **in memory** — no local files written
- Filters by activity type: Running, Trail Running, Walking, Cycling
- Extracts **VO₂ Max** from `.fit` files via `garmin_fit_sdk`
- Pulls additional metrics from the API: distance, avg/max HR, calories, elevation gain
- **Interactive panel selection** — choose which metrics to visualize each run
- Color-coded scatter points by activity type across all panels

---

## Dashboard panels

**Medium article:** [Visualise your precise VO₂ Max from Garmin data in Python](https://medium.com/@daniel.lepold/visualise-your-precise-vo%E2%82%82-max-from-garmin-data-in-python-2d76e50e437c)

At startup you choose which panels to display (1, 2 or all 3):

| # | Panel | Source |
|---|---|---|
| 1 | VO₂ Max progression | FIT file (message 140) |
| 2 | Distance per activity (km) | Garmin Connect API |
| 3 | Average heart rate | Garmin Connect API |

```
What would you like to plot?
  1  VO₂ Max progression
  2  Distance per activity
  3  Average heart rate

Enter numbers separated by commas (e.g. 1,3) or press Enter for all:
```

![Sample output](src/sample_result.png)

---

## Morning HRV and Poincaré plot

A six-minute recovery check you can do at home with a Garmin watch and a chest strap. The `hrv` command reads the beat-to-beat (RR) intervals from the recording, cleans them, computes the standard HRV metrics, draws a Poincaré plot, and compares the result with your own normal range over the last four weeks to suggest how hard to train today.

**Medium article:** [A free recovery check at home: morning HRV with a Garmin and a chest strap](https://medium.com/@daniel.lepold/a-free-recovery-check-at-home-morning-hrv-with-a-garmin-and-a-chest-strap-e1f4a0a82dd3)

### What you need

- A Garmin watch with **Log HRV**: Settings > System > Advanced > Data Recording > Log HRV (the menu path varies a little between models).
- A chest strap paired with the watch (e.g. Garmin HRM series or Polar H10). The optical wrist sensor does not record RR intervals.

### The protocol

1. Measure right after waking, after the bathroom, before coffee and before checking your phone; same time and same position every day.
2. Put on the strap (moisten the electrodes), sit down, and start an ordinary indoor activity (e.g. *Other* or *Cardio*), not a Health Snapshot.
3. Sit still and breathe normally for about 6.5 minutes. The first minute is skipped while your heart rate settles; the next 5 minutes are analysed.
4. Save the activity. Either download it with `--download`, or export it from Garmin Connect web (activity > gear icon > *Export Original*) and use `--file`.

### Run it

```bash
cd src
python main.py hrv --file ~/Downloads/1234567890.zip          # a local .fit or .zip
python main.py hrv --download --days 7                         # last 7 days from Garmin Connect
python main.py hrv --file a.zip --file b.zip --out ../out      # several days, save the PNGs
```

```
2026-12-17  accepted  beats 278  artefacts 0.0%
  mean HR 55.8 bpm  RMSSD 43.8 ms  lnRMSSD 3.78  SDNN 44.9 ms
  SD1 31.0 ms  SD2 55.5 ms  SD1/SD2 0.56
  7-day lnRMSSD 3.75 (n=7)  baseline 3.72 (n=26)  band 3.65-3.79
  Train as planned.
```

| Option | Default | Meaning |
|---|---|---|
| `--settle` | 60 | seconds skipped at the start |
| `--window` | 300 | analysis window in seconds; a recording with less than 240 s of usable data is rejected |
| `--max-artefacts` | 5.0 | reject the recording above this percentage of corrected beats |
| `--axis-min`, `--axis-max` | 500, 1500 | fixed Poincaré axes (ms), so plots from different days compare side by side |
| `--history` | `~/.garmin-fit-parser/morning_hrv.csv` | where accepted days are stored |
| `--out DIR` |  | save `poincare_<date>.png` and `trend_<date>.png` |
| `--no-plot`, `--no-history` |  | skip the plot windows / don't read or write the history |

![Example Poincaré plot](docs/figures/poincare-example.png)

The ellipse is drawn at 2 × SD1 across the identity line and 2 × SD2 along it, so it encloses most of the points. A rested morning gives a long, wide ellipse; a tired one a small, round cloud at a faster heart rate:

![Rested vs tired morning](docs/figures/poincare-rested-vs-tired.png)

![Example trend](docs/figures/trend-example.png)

*All figures are made from synthetic data (`python docs/figures/make_figures.py`).*

### What it computes

- **Cleaning.** RR values outside 300–2000 ms are dropped (this also removes the 5000 ms placeholders Garmin writes when the strap loses contact). The remaining beats are classified and corrected with the Lipponen & Tarvainen (2019) algorithm, as implemented in [NeuroKit2](https://github.com/neuropsychology/NeuroKit). A recording with more than 5% corrected beats, or less than 240 s of usable data, is rejected.
- **Metrics.** Mean HR, RMSSD, lnRMSSD, SDNN, and the Poincaré descriptors SD1 = RMSSD/√2 and SD2 = √(2·SDNN² − SD1²) (Brennan et al. 2001).
- **Trend.** lnRMSSD; the 7-day rolling mean needs at least 3 measurements in the week (Plews et al. 2014). The normal range is the mean ± 0.5 SD of the previous 28 days, today excluded, from at least 14 measurements (Nuuttila et al. 2022).
- **Decision.** Today and the 7-day mean both below the range: rest or very easy. The 7-day mean below: easy only. Today below: easy, no intervals. Otherwise: train as planned (Kiviniemi et al. 2007; Plews et al. 2012, 2013). A 7-day mean above the range never upgrades the day; it adds a warning, because HRV can rise with overreaching (Le Meur et al. 2013).

The 1-minute settling period follows Flatt & Esco (2016) and Krejčí et al. (2018), who found one minute enough for lnRMSSD to stabilise; both measured lying down, so for a seated recording it is an extrapolation. The 240 s minimum and the 5% artefact limit are practical choices of this tool, not values from a study.

Your history stays on your machine in `~/.garmin-fit-parser/`. Nothing is uploaded anywhere. This is a training aid, not a medical device.

---

## Quick start

### 1. Clone

```bash
git clone https://github.com/DanielLepold/garmin-fit-parser.git
cd garmin-fit-parser
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run (CLI)

```bash
cd src
python main.py --email your@email.com --number 50
```

Password is entered interactively (hidden input). On first run with 2FA enabled you will be prompted for the code — tokens are then cached to `~/.garminconnect/` so all future runs skip 2FA.

---

## CLI options

```
--email     Garmin account email  (or set GARMIN_EMAIL env var)
--number    Number of recent activities to fetch  (default: 50)
--gui       Launch the tkinter GUI instead of CLI
```

For the morning HRV check, see `python main.py hrv --help` and the [section above](#morning-hrv-and-poincaré-plot).

### Environment variables (optional)

```bash
export GARMIN_EMAIL=your@email.com
export GARMIN_PASSWORD=yourpassword
python main.py
```

### GUI mode

```bash
python main.py --gui
```

A checkbox dialog lets you pick the panels before the chart is rendered.

---

## 2FA / token caching

On first login with 2FA enabled:

1. A prompt appears: `Enter Garmin 2FA code:`
2. Enter the code from your authenticator app or email
3. Tokens are saved to `~/.garminconnect/`
4. All subsequent runs load the cached tokens — no 2FA prompt

To force a fresh login (e.g. after token expiry), delete `~/.garminconnect/`.

---

## Manual smoke test

A template script is committed at `src/test_run.py.example`. Copy it, fill in your credentials, and run it locally. The filled-in file is gitignored and never committed.

```bash
cp src/test_run.py.example src/test_run.py
```

Open `src/test_run.py` and set your credentials:

```python
EMAIL = "your@email.com"
PASSWORD = "yourpassword"
ACTIVITY_COUNT = 10   # keep small for a quick test
```

Then run:

```bash
cd src
python test_run.py
```

### Example output

```
────────────────────────────────────────────────────────────
  1 / 4  Authentication
────────────────────────────────────────────────────────────
✅ Logged in using saved tokens
  ✅  Login succeeded

────────────────────────────────────────────────────────────
  2 / 4  Activity download
────────────────────────────────────────────────────────────
⬇️  Morning Run (running, 2025-05-10 07:42:00)
⬇️  Trail Adventure (trail_running, 2025-05-08 09:15:00)
  ✅  Got at least one activity  (8 activities)
  ✅  Activity has 'name'
  ✅  Activity has 'time'
  ✅  Activity has 'type'
  ✅  Activity has 'data' (bytes)
  ✅  Activity has 'distance_km'  (9.87 km)
  ✅  Activity has 'avg_hr'  (148 bpm)
  ✅  Activity has 'calories'  (612 kcal)

  First activity: Morning Run | running | 2025-05-10 07:42:00
  dist=9.87 km, avg_hr=148 bpm, calories=612 kcal, elev=84 m

────────────────────────────────────────────────────────────
  3 / 4  FIT file parsing (VO2 Max)
────────────────────────────────────────────────────────────
📂 Parsing: Morning Run
📂 Parsing: Trail Adventure
  ✅  Parsing ran without errors
  ✅  At least one VO2 Max found  (6/8 activities)
    Morning Run: VO2 Max = 51.3
    Trail Adventure: VO2 Max = 51.1

────────────────────────────────────────────────────────────
  4 / 4  Dashboard
────────────────────────────────────────────────────────────
  Rendering dashboard — close the window to finish the test.
  ✅  Dashboard rendered

────────────────────────────────────────────────────────────
  Done
────────────────────────────────────────────────────────────
  Tested 8 activities, 6 with VO2 Max values.
```

---

## Project structure

```
garmin-fit-parser/
├── src/
│   ├── main.py            # Entry point — CLI and GUI launcher
│   ├── garmin_service.py  # Garmin Connect auth + activity download
│   ├── fit_sdk_parser.py  # FIT file decoder — extracts VO₂ Max
│   ├── visualisation.py   # Multi-panel matplotlib dashboard
│   ├── gui.py             # tkinter GUI (--gui flag)
│   ├── utils.py           # FIT zip extraction helper
│   ├── rr_extract.py      # RR intervals from FIT hrv messages
│   ├── artefacts.py       # RR pre-filter + Lipponen & Tarvainen correction (NeuroKit2)
│   ├── hrv_metrics.py     # Window selection, RMSSD, SDNN, SD1, SD2
│   ├── hrv_history.py     # Local history, 7-day mean, normal range, decision
│   ├── poincare_plot.py   # Poincaré and trend plots
│   └── synthetic.py       # Synthetic RR series for tests and examples
├── tests/                 # pytest suite (pip install -r requirements-dev.txt; pytest)
├── docs/article/          # Medium article draft for the morning HRV check
├── docs/figures/          # Example figures from synthetic data (make_figures.py)
├── requirements.txt
└── README.md
```

---

## Requirements

- Python 3.12+
- `garminconnect==0.2.26`
- `garmin-fit-sdk==21.158.0`
- `matplotlib==3.10.1`
- `numpy==2.2.5`
- `neurokit2==0.3.0` (MIT; pulls in scipy and pandas)
- `tkinter` (bundled with Python)

---

## Privacy & GDPR

This tool runs **entirely on your local machine**. No data is collected, transmitted, or stored by this project beyond what is strictly necessary for authentication.

| Data | How it is handled |
|---|---|
| Email & password | Entered at runtime only. Never written to disk by this tool. |
| Garmin OAuth tokens | Saved locally to `~/.garminconnect/` on your machine. Never sent anywhere except to Garmin's own servers. Delete this folder at any time to remove them. |
| Activity data (FIT files, HR, distance, etc.) | Fetched from Garmin Connect and held in memory for the duration of the process. Nothing is written to disk. |
| VO₂ Max and other health metrics | Processed in memory and displayed locally. Never logged, stored, or transmitted. |
| Morning HRV results | The `hrv` command keeps one row per day in `~/.garmin-fit-parser/morning_hrv.csv` on your machine (disable with `--no-history`), and saves PNGs only if you pass `--out`. Never transmitted. |

All communication goes directly between your machine and the official [Garmin Connect API](https://connect.garmin.com). This project has no backend, no analytics, and no third-party integrations.

---

## Disclaimer

Not affiliated with Garmin. Use at your own discretion.

---

## License

[MIT](LICENSE)
