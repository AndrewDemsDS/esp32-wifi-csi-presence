"""Save the lines the board sends over Wi-Fi into a file, like capture.py.

Usage:  python tools/capture_wifi.py data/presence/s01_home.csv
Stops by itself after 185 s (three 60 s blocks).

NEW (not from the labs): a UDP socket from the Python standard library.
"""
import socket
import sys
import time

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 4280))   # DATA_PORT on the board

rows = 0
end = time.time() + 185
with open(sys.argv[1], "w") as out:
    while time.time() < end:
        line = sock.recv(2048).decode().strip()
        out.write(line + "\n")
        rows += 1
        if rows % 100 == 0:
            print(rows, "rows")
print("saved", rows, "rows")
