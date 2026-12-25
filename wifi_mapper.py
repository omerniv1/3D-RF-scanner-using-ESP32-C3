#!/usr/bin/env python3
"""Record Wi-Fi signal strength at positions you measure and type in.

Stand at a spot, enter its x y z in meters, and hold still while the ESP32-C3 scans.
Repeat for as many spots as you like. Results are added to a CSV file.
"""
import argparse
import csv
import re
import sys
import time
from pathlib import Path

import serial
from serial.tools import list_ports

BAUD_RATE = 115200
ESPRESSIF_USB_VENDOR_ID = 0x303A
SETTLE_SECONDS = 5  # throw away the scan that was running while you walked here
CSV_HEADER = ["timestamp", "x_m", "y_m", "z_m", "ssid", "bssid", "rssi_dbm", "channel"]

# The SSID may contain commas; the three fields after it cannot.
SCAN_LINE = re.compile(r"^(.*),((?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}),(-?\d{1,3}),(\d{1,2})$")
NUMBER = re.compile(r"^-?\d+(\.\d+)?$")
BANNERS = ("STARTING", "DATA_FORMAT")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", help="serial port, e.g. COM5 or /dev/ttyACM0 (default: find the ESP32)")
    parser.add_argument("--out", type=Path, default=Path("wifi_survey.csv"), help="CSV file to add to")
    parser.add_argument("--seconds", type=int, default=20, help="recording time per spot")
    return parser.parse_args()


def find_esp32_port():
    ports = [p.device for p in list_ports.comports() if p.vid == ESPRESSIF_USB_VENDOR_ID]
    if len(ports) != 1:
        sys.exit(f"Expected exactly one ESP32 on USB, found {ports}. Pass --port to choose one.")
    return ports[0]


def parse_scan_line(line):
    """Return (ssid, bssid, rssi, channel), or None if the line is not a scan result."""
    match = SCAN_LINE.match(line)
    if match is None:
        return None
    ssid, bssid, rssi, channel = match.groups()
    return ssid, bssid.upper(), int(rssi), int(channel)


def parse_position(text):
    """Return (x, y, z) in meters, or None if the text is not three numbers."""
    parts = text.replace(",", " ").split()
    if len(parts) != 3 or not all(NUMBER.match(p) for p in parts):
        return None
    return tuple(float(p) for p in parts)


def read_scans(port, seconds):
    """Collect scan results for the given time. Rejected lines are reported, never hidden."""
    results = []
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        raw = port.readline()
        if not raw.endswith(b"\n"):
            continue  # read timed out before a full line arrived
        line = raw.decode("utf-8", errors="replace").strip("\r\n")
        result = parse_scan_line(line)
        if result is None:
            # Checked after parsing, because a network name may start like a banner.
            if line and not line.startswith(BANNERS):
                print(f"  ignored unexpected line: {line!r}", file=sys.stderr)
            continue
        results.append(result)
    return results


def open_survey_file(path):
    is_new = not path.exists() or path.stat().st_size == 0
    if not is_new:
        with path.open(newline="", encoding="utf-8") as existing:
            if next(csv.reader(existing)) != CSV_HEADER:
                sys.exit(f"{path} is from another version of this tool. Use a different --out file.")
    survey = path.open("a", newline="", encoding="utf-8")
    writer = csv.writer(survey)
    if is_new:
        writer.writerow(CSV_HEADER)
    return survey, writer


def main():
    args = parse_args()
    if args.seconds < 5:
        sys.exit("--seconds must be at least 5, because one full scan takes about 4 seconds.")
    port_name = args.port or find_esp32_port()
    survey, writer = open_survey_file(args.out)

    with survey, serial.Serial(port_name, BAUD_RATE, timeout=1) as port:
        print(f"Reading {port_name}, saving to {args.out}")
        print("Pick one corner as 0 0 0. Enter each position as: x y z (meters). Empty line to finish.")
        while True:
            text = input("\nPosition: ").strip()
            if not text:
                break
            position = parse_position(text)
            if position is None:
                print("Please enter three numbers, for example: 2.5 4 1")
                continue

            print(f"  hold still for {SETTLE_SECONDS + args.seconds} seconds...")
            settle_until = time.monotonic() + SETTLE_SECONDS
            while time.monotonic() < settle_until:
                port.readline()
            port.reset_input_buffer()
            port.readline()  # may be the tail of a line cut by the reset

            results = read_scans(port, args.seconds)
            if not results:
                print("  heard nothing here. Check the board and its firmware, then try again.")
                continue
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            for ssid, bssid, rssi, channel in results:
                writer.writerow([timestamp, *position, ssid, bssid, rssi, channel])
            survey.flush()
            print(f"  saved {len(results)} readings from {len({r[1] for r in results})} access points")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Finished spots are saved.")
    except serial.SerialException as error:
        sys.exit(f"\nSerial port problem: {error}\nFinished spots are saved.")
