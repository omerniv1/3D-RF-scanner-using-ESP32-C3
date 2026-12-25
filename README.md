# 3D Wi-Fi signal mapper with an ESP32-C3

Measure Wi-Fi signal strength at real positions in a room or building, then see it as a 3D map. An ESP32-C3 listens for nearby 2.4 GHz access points and a Python script records what it hears at each spot you measure.

![Example 3D signal map made from simulated data](examples/simulated_map.png)

*This picture uses the simulated data in `examples/`. It shows the output format, not a real building.*

## How it works

```
ESP32-C3 ──USB serial──► wifi_mapper.py ──► wifi_survey.csv ──► render_map.py ──► 3D map
listens for beacons      adds the position
                         you measured
```

1. The ESP32-C3 scans the 2.4 GHz channels and prints each access point's name, BSSID, signal strength (RSSI) and channel.
2. You stand at a spot, type its position in meters, and hold still while the script records.
3. The map shows one access point at a time, with the median reading at each spot.

## What you need

- An ESP32-C3 board and a USB **data** cable
- Python 3.9 or newer
- [Arduino IDE](https://www.arduino.cc/en/software) with the [ESP32 core](https://github.com/espressif/arduino-esp32)
- A tape measure
- Optional: this [3D printed case](https://www.printables.com/model/1726412-case-for-esp32-c3-super-mini-w-antenna-and-wall-mo)

## Setup

**1. Flash the board.** In the Arduino IDE, open `firmware/rf_scanner/rf_scanner.ino`, then:

- Install "esp32 by Espressif Systems" in the Boards Manager
- Choose the board **ESP32C3 Dev Module**
- Set **USB CDC On Boot** to **Enabled**, or nothing will be printed over USB
- Upload, then close the Serial Monitor so the port is free

**2. Install the Python packages.**

Windows:

```powershell
py -m pip install -r requirements.txt
```

Linux:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
sudo usermod -aG dialout $USER   # access to the serial port; log out and in again
```

If you use the Flatpak version of the Arduino IDE, let it reach the board:

```bash
flatpak override --user --device=all cc.arduino.arduinoide
```

## Use

On Windows, type `py` instead of `python3`.

Try the map without any hardware:

```bash
python3 render_map.py examples/simulated_survey.csv
```

Record a survey. Pick one corner of the area as `0 0 0` and measure from there:

```bash
python3 wifi_mapper.py
```

```
Position: 0 0 1
  hold still for 25 seconds...
  saved 48 readings from 9 access points
```

Draw it:

```bash
python3 render_map.py --list                        # access points in the survey
python3 render_map.py --bssid AA:BB:CC:DD:EE:FF     # map one of them
```

The script finds the board by itself. If it can't, pass the port: `--port COM5` or `--port /dev/ttyACM0`.

## Limitations

- 2.4 GHz only, because that is the only Wi-Fi band the ESP32-C3 has.
- Positions are as accurate as your tape measure. There is no automatic tracking.
- It shows signal strength only at the spots you measured and does not fill in the space between them.
- It lists access points. It does not capture traffic or detect attacks.

## Privacy

A real survey contains the BSSIDs of access points around you, which can reveal where you live. `.gitignore` keeps survey files out of git. Think before you share one.

## Status

- The Python scripts are tested against a simulated serial port.
- The firmware in this repository is a new version and has **not yet been verified on a real board**.
- Earlier versions of this project generated map positions from the clock instead of measuring them. That code is gone, and surveys recorded with it do not work with this version.
- Next: a wireless security sensor that sends alerts to a Wazuh SIEM.

## Built with

[arduino-esp32](https://github.com/espressif/arduino-esp32), [pySerial](https://github.com/pyserial/pyserial), [pandas](https://github.com/pandas-dev/pandas) and [Matplotlib](https://github.com/matplotlib/matplotlib).
