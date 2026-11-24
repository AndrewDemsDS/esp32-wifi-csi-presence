"""Write 5 fake presence sessions, to test the PC tools before real data exists.

Run from the project folder:  python tools/presence_make_fake.py
Writes data/presence/sample/fake_01.csv ... fake_05.csv in the logger format
t_ms,rssi,label,a0..a63, 20 frames per second. The numbers are made up:
  EMPTY  (0): steady amplitudes with a little noise
  STILL  (1): more noise and a slow breathing wave
  MOVING (2): large swings, each subcarrier with its own phase
"""
import numpy as np

np.random.seed(428)  # the same files every time

# Each session is a list of (label, seconds), in different orders, like pressing BOOT.
SESSIONS = [
    [(0, 15), (1, 15), (2, 15), (0, 10)],
    [(2, 12), (1, 15), (0, 15), (2, 10)],
    [(1, 15), (0, 12), (2, 15), (1, 10)],
    [(0, 10), (2, 15), (1, 15), (0, 12)],
    [(1, 12), (2, 12), (0, 15), (1, 12)],
]

# The channel with nobody there: a smooth bump across the 64 subcarriers.
# Subcarriers 0 and 27..37 are empty guard slots and read 0 on the board too.
base = 30 + 12 * np.sin(np.linspace(0, 3 * np.pi, 64))
base[0] = 0
base[27:38] = 0

for number in range(len(SESSIONS)):
    path = f"data/presence/sample/fake_{number + 1:02d}.csv"
    t_ms = 5000  # the board has been on for a few seconds before the first frame
    with open(path, "w") as f:
        f.write("# fake session made by tools/presence_make_fake.py, not real data\n")
        f.write("t_ms,rssi,label," + ",".join(f"a{i}" for i in range(64)) + "\n")
        for label, seconds in SESSIONS[number]:
            n = seconds * 20
            t = np.arange(n) / 20  # seconds since the start of this block
            if label == 0:
                amps = base + np.random.normal(0, 0.4, (n, 64))
                rssi = -55 + np.random.normal(0, 0.3, n)
            elif label == 1:
                breathing = 0.8 * np.sin(2 * np.pi * 0.25 * t)  # one breath every 4 s
                amps = base + breathing[:, None] + np.random.normal(0, 1.0, (n, 64))
                rssi = -56 + np.random.normal(0, 0.6, n)
            else:
                phase = np.random.uniform(0, 2 * np.pi, 64)
                speed = np.random.uniform(0.3, 1.0)  # swings per second
                amps = base + 8 * np.sin(2 * np.pi * speed * t[:, None] + phase) \
                    + np.random.normal(0, 1.5, (n, 64))
                rssi = -58 + 3 * np.sin(2 * np.pi * speed * t) + np.random.normal(0, 1.0, n)
            amps[:, base == 0] = 0
            amps = np.clip(np.round(amps), 0, 255).astype(int)  # 0..255, like the board
            rssi = np.round(rssi).astype(int)
            for k in range(n):
                f.write(f"{t_ms},{rssi[k]},{label}," + ",".join(str(a) for a in amps[k]) + "\n")
                t_ms += 50
    print("wrote", path)
