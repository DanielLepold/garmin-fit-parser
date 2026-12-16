import argparse
import getpass
import os
import sys
from datetime import date, datetime, timedelta


def add_login_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--email", default=os.getenv("GARMIN_EMAIL"), help="Garmin account email (or set GARMIN_EMAIL env var)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Download and visualize Garmin activities",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        epilog="Without a command: the VO2 max / distance / heart rate dashboard. "
               "Run 'main.py hrv --help' for the morning HRV check.",
    )
    add_login_options(parser)
    parser.add_argument("--number", type=int, default=50, help="Number of recent activities to fetch")
    parser.add_argument("--gui", action="store_true", help="Launch tkinter GUI instead of CLI")

    sub = parser.add_subparsers(dest="command", metavar="{hrv}")
    hrv = sub.add_parser(
        "hrv",
        help="Morning HRV: RR-interval metrics, Poincaré plot and trend from a chest strap recording",
        description="Analyse a ~6 minute seated morning recording (chest strap, 'Log HRV' on): "
                    "RR metrics, Poincaré plot, and lnRMSSD trend against your personal range.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    source = hrv.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", action="append", metavar="PATH", help="Local .fit or .zip file (repeatable)")
    source.add_argument("--download", action="store_true", help="Fetch recent recordings from Garmin Connect")
    add_login_options(hrv)
    hrv.add_argument("--days", type=int, default=7, help="With --download: recordings from the last N days")
    hrv.add_argument("--number", type=int, default=30, help="With --download: how many recent activities to check")
    hrv.add_argument("--settle", type=float, default=60.0, help="Seconds skipped at the start")
    hrv.add_argument("--window", type=float, default=300.0, help="Analysis window length in seconds")
    hrv.add_argument("--max-artefacts", type=float, default=5.0, help="Reject a recording above this artefact percentage")
    hrv.add_argument("--axis-min", type=float, default=500.0, help="Poincaré axis minimum (ms)")
    hrv.add_argument("--axis-max", type=float, default=1500.0, help="Poincaré axis maximum (ms)")
    hrv.add_argument("--history", default=os.path.expanduser("~/.garmin-fit-parser/morning_hrv.csv"),
                     help="History CSV (kept locally, outside the repo)")
    hrv.add_argument("--out", metavar="DIR", help="Save the plots as PNG into this folder")
    hrv.add_argument("--no-plot", action="store_true", help="Don't open plot windows")
    hrv.add_argument("--no-history", action="store_true", help="Don't read or write the history file")
    return parser


def ask_password() -> str:
    return os.getenv("GARMIN_PASSWORD") or getpass.getpass("Garmin password: ")


def run_dashboard(args) -> None:
    import garmin_service as GS
    import fit_sdk_parser as FSP
    import visualisation

    if args.gui:
        import gui
        gui.GarminDownloaderGUI().run()
        return

    email = args.email or input("Garmin email: ")
    password = ask_password()

    service = GS.GarminService(email, password)
    results = service.download_activities(number=args.number)

    if not results:
        print("No supported activities found.")
        sys.exit(0)

    FSP.Parser(results).parse_vo2_max_values()
    selected_panels = visualisation.ask_panels()
    visualisation.plot_dashboard(results, panels=selected_panels)


# --- morning HRV -------------------------------------------------------------

def _local_date(start: datetime | None, fallback: date) -> date:
    if start is None:
        return fallback
    return start.astimezone().date() if start.tzinfo else start.date()


def _recordings_from_files(paths: list[str]) -> tuple[list[tuple], int]:
    import rr_extract

    recordings, failures = [], 0
    for path in paths:
        try:
            with open(path, "rb") as f:
                rr, start = rr_extract.read_recording(f.read())
        except rr_extract.NoRRDataError as e:
            print(f"{path}: {e}", file=sys.stderr)
            failures += 1
            continue
        except (OSError, ValueError) as e:
            print(f"{path}: {e}", file=sys.stderr)
            failures += 1
            continue
        fallback = datetime.fromtimestamp(os.path.getmtime(path)).date()
        recordings.append((_local_date(start, fallback), path, rr))
    return recordings, failures


def _recordings_from_garmin(args) -> list[tuple]:
    import garmin_service as GS
    import rr_extract

    email = args.email or input("Garmin email: ")
    service = GS.GarminService(email, ask_password())
    since = date.today() - timedelta(days=args.days - 1)
    recordings = []
    for activity in service.download_recent(args.number):
        when = activity["time"].date() if activity.get("time") else None
        if when is None or when < since:
            continue
        try:
            rr, start = rr_extract.read_recording(activity["data"])
        except (rr_extract.NoRRDataError, ValueError):
            continue
        recordings.append((_local_date(start, when), f"{activity['name']} ({activity['id']})", rr))
    if not recordings:
        print(f"No recordings with RR intervals in the last {args.days} days.", file=sys.stderr)
    return recordings


def _fmt(value, spec):
    return "-" if value is None else format(value, spec)


def print_day(result, trend: dict | None) -> None:
    status = "accepted" if result.accepted else f"rejected ({result.reason})"
    print(f"{result.date.isoformat()}  {status}  beats {result.n_beats}  artefacts {result.artefact_percent:.1f}%")
    print(f"  mean HR {result.mean_hr:.1f} bpm  RMSSD {result.rmssd:.1f} ms  "
          f"lnRMSSD {result.ln_rmssd:.2f}  SDNN {result.sdnn:.1f} ms")
    print(f"  SD1 {result.sd1:.1f} ms  SD2 {result.sd2:.1f} ms  SD1/SD2 {result.sd1_sd2:.2f}")
    if trend is None:
        print("  Not used for the trend.")
        return
    seven = (f"7-day lnRMSSD {_fmt(trend['rolling7'], '.2f')} (n={trend['n7']})"
             if trend["rolling7"] is not None else f"7-day lnRMSSD: not enough data (n={trend['n7']})")
    if trend["baseline"] is not None:
        base = (f"baseline {trend['baseline']:.2f} (n={trend['n_baseline']})  "
                f"band {trend['band_low']:.2f}-{trend['band_high']:.2f}")
    else:
        base = f"baseline: building (n={trend['n_baseline']})"
    print(f"  {seven}  {base}")
    print(f"  {trend['decision']}")


def run_hrv(args) -> int:
    import hrv_history
    import hrv_metrics

    if args.file:
        recordings, failures = _recordings_from_files(args.file)
    else:
        recordings, failures = _recordings_from_garmin(args), 0
    if not recordings:
        return 1

    history = [] if args.no_history else hrv_history.load(args.history)
    analysed = []
    for day, label, rr in sorted(recordings, key=lambda r: r[0]):
        result, series = hrv_metrics.analyse_with_series(
            rr, day, settle_s=args.settle, window_s=args.window, max_artefacts=args.max_artefacts)
        trend = None
        if result.accepted:
            history = [h for h in history if h.date != result.date] + [result]
            if not args.no_history:
                hrv_history.append(result, args.history)
            trend = hrv_history.trend(history, result.date)
        print(f"# {label}")
        print_day(result, trend)
        print()
        analysed.append((result, series, trend))

    if args.out or not args.no_plot:
        import matplotlib.pyplot as plt
        import poincare_plot

        if args.out:
            os.makedirs(args.out, exist_ok=True)
        result, series, trend = analysed[-1]
        tag = result.date.isoformat()
        plot_poincare_path = os.path.join(args.out, f"poincare_{tag}.png") if args.out else None
        poincare_plot.plot_poincare(series["rr_kept"], series["flagged"], result,
                                    axis=(args.axis_min, args.axis_max),
                                    save_path=plot_poincare_path, show=False, close=args.no_plot)
        if any(h.accepted for h in history):
            trend_path = os.path.join(args.out, f"trend_{tag}.png") if args.out else None
            poincare_plot.plot_trend(history, trend, save_path=trend_path, show=False, close=args.no_plot)
        if args.out:
            print(f"Plots saved to {args.out}")
        if not args.no_plot:
            plt.show()

    return 1 if failures else 0


def main():
    args = build_parser().parse_args()
    if args.command == "hrv":
        sys.exit(run_hrv(args))
    run_dashboard(args)


if __name__ == "__main__":
    main()
