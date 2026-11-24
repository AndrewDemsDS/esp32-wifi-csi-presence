"""Save the CSV lines a board prints over USB into a file on the PC.

Usage:  python tools/capture.py /dev/ttyACM0 data/presence/empty_01.csv
Stop with Ctrl+C. Works for both loggers (floor and presence).

NEW (not from the labs): pyserial, the standard Python library for serial ports
(https://pyserial.readthedocs.io). The labs read the board in the PlatformIO or Thonny
serial monitor; this script does the same but writes the lines to a file for pandas.
"""
import sys
import serial

port, out_path = sys.argv[1], sys.argv[2]

# Open with pyserial's default settings and do not change DTR/RTS:
# on the T-Beam S3 changing them can reboot the board into download mode.
board = serial.Serial(port, 115200, timeout=1)

rows = 0
with open(out_path, "w") as out:
    try:
        while True:
            line = board.readline().decode(errors="ignore").strip()
            if not line or line.startswith("#"):
                continue          # empty, or a comment line from the board
            if line[0].isalpha() and rows > 0:
                continue          # a repeated header after a board reset
            out.write(line + "\n")
            rows += 1
            if rows % 100 == 0:
                print(rows, "rows")
    except KeyboardInterrupt:
        pass
print("saved", rows, "rows to", out_path)
