#!/usr/bin/env python3
"""Draw a 3D map of one access point's signal strength from a survey CSV."""
import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

REQUIRED_COLUMNS = ["x_m", "y_m", "z_m", "ssid", "bssid", "rssi_dbm"]
WEAKEST_DBM, STRONGEST_DBM = -90, -30


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?", default=Path("wifi_survey.csv"))
    parser.add_argument("--list", action="store_true", help="list the access points in the file and exit")
    parser.add_argument("--bssid", help="access point to draw (default: the one heard at the most spots)")
    parser.add_argument("--title", help="chart title (default: the network name)")
    parser.add_argument("--save", type=Path, help="write an image instead of opening a window")
    return parser.parse_args()


def load_survey(path):
    if not path.exists():
        sys.exit(f"{path} not found. Record a survey with wifi_mapper.py first.")
    survey = pd.read_csv(path, keep_default_na=False, dtype={"ssid": str})
    missing = [c for c in REQUIRED_COLUMNS if c not in survey.columns]
    if missing:
        sys.exit(f"{path} is missing columns {missing}. Record it with the current wifi_mapper.py.")
    if survey.empty:
        sys.exit(f"{path} has no readings yet.")
    return survey


def average_per_spot(survey):
    """One row per access point per position, with the median of its repeated readings."""
    return survey.groupby(["bssid", "x_m", "y_m", "z_m"], as_index=False).agg(
        ssid=("ssid", "first"), rssi_dbm=("rssi_dbm", "median"))


def summarize(spots):
    return spots.groupby("bssid").agg(
        ssid=("ssid", "first"), spots=("rssi_dbm", "size"), strongest_dbm=("rssi_dbm", "max")
    ).sort_values(["spots", "strongest_dbm"], ascending=False)


def draw(points, title):
    fig = plt.figure(figsize=(10, 7))
    ax = fig.add_subplot(projection="3d")
    dots = ax.scatter(points["x_m"], points["y_m"], points["z_m"], c=points["rssi_dbm"],
                      cmap="viridis", vmin=WEAKEST_DBM, vmax=STRONGEST_DBM,
                      s=110, edgecolors="black", depthshade=False)
    ax.set_title(title, parse_math=False)  # a network name may contain "$"
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_zlabel("z (m)")
    fig.colorbar(dots, ax=ax, shrink=0.6, pad=0.12, label="Signal strength (dBm, higher is stronger)")


def main():
    args = parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # network names can be in any language
    spots = average_per_spot(load_survey(args.csv))
    summary = summarize(spots)
    if args.list:
        print(summary.to_string())
        return

    bssid = args.bssid.upper() if args.bssid else summary.index[0]
    if bssid not in summary.index:
        sys.exit(f"{bssid} is not in {args.csv}. Use --list to see what is.")
    title = args.title or f"Signal of {summary.loc[bssid, 'ssid'] or '(hidden network)'}"
    draw(spots[spots["bssid"] == bssid], title)
    if args.save:
        plt.savefig(args.save, dpi=130, bbox_inches="tight")
        print(f"saved {args.save}")
    else:
        plt.show()


if __name__ == "__main__":
    main()
