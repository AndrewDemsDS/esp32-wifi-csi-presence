"""Cut a presence session (one CSV from the logger) into windows with 4 features each.

The board (presence/include/csi_features.h) computes exactly the same numbers:
  - a window is 20 frames (about 1 s), a new window starts every 10 frames (frame 0, 10, 20, ...)
  - m[t] = mean of the 64 amplitudes of frame t
  - f0 motion   = standard deviation of m[t] over the window
  - f1 sc_std   = mean over the 64 subcarriers of the standard deviation of that subcarrier
  - f2 rssi_std = standard deviation of the RSSI over the window
  - f3 jump     = mean of |m[t] - m[t-1]| over the 19 neighbouring pairs
  - standard deviation is the population one (divide by N), numpy's default
  - a window keeps its label only if all 20 frames have the same label
"""
import numpy as np
import pandas as pd

WINDOW = 20
HOP = 10
AMP_COLUMNS = [f"a{i}" for i in range(64)]
FEATURES = ["f0_motion", "f1_sc_std", "f2_rssi_std", "f3_jump"]
COLUMNS = ["t_ms", "rssi", "label"] + AMP_COLUMNS


def load_session(path):
    # NEW: read_csv options not shown in class. comment="#" skips the board's comment lines.
    # header=None with names=COLUMNS gives the column names here, so a file still loads when
    # capture.py started after the board printed its header line. If the header line is in
    # the file, the row filter below removes it, and reset_index numbers the rows from 0 again.
    frames = pd.read_csv(path, comment="#", header=None, names=COLUMNS)
    frames = frames[frames["t_ms"] != "t_ms"]
    return frames.astype(int).reset_index(drop=True)


def window_features(amps, rssi):
    # amps: 20 x 64 array, rssi: 20 values.
    m = amps.mean(axis=1)               # mean amplitude of each frame
    motion = m.std()                    # f0
    sc_std = amps.std(axis=0).mean()    # f1: std of each subcarrier, then the mean
    rssi_std = rssi.std()               # f2
    jump = np.abs(m[1:] - m[:-1]).mean()  # f3: the 19 steps m[t] - m[t-1]
    return [motion, sc_std, rssi_std, jump]


def session_windows(frames, keep_mixed=False):
    # One row per window: t_ms (last frame of the window), f0..f3, label.
    # Windows that mix two labels are dropped, or kept with label -1 when keep_mixed=True
    # (the board computes every window, so the parity check needs them all).
    amps = frames[AMP_COLUMNS].values.astype(float)
    rssi = frames["rssi"].values.astype(float)
    labels = frames["label"].values
    t_ms = frames["t_ms"].values

    rows = []
    for start in range(0, len(frames) - WINDOW + 1, HOP):
        end = start + WINDOW
        if np.all(labels[start:end] == labels[start]):
            label = labels[start]
        elif keep_mixed:
            label = -1
        else:
            continue
        rows.append([t_ms[end - 1]] + window_features(amps[start:end], rssi[start:end]) + [label])
    return pd.DataFrame(rows, columns=["t_ms"] + FEATURES + ["label"])


def window_table(paths):
    # Windows of several sessions one after the other. The session column is the file name.
    tables = []
    for path in paths:
        table = session_windows(load_session(path))
        table["session"] = path
        tables.append(table)
    return pd.concat(tables, ignore_index=True)


def trim(table):
    # NEW: drop the first 8 s and the last 3 s of each block (one label in one session).
    # In those seconds the person is still walking out or sitting down, so the label is wrong.
    new_block = (table["label"] != table["label"].shift()) | (table["session"] != table["session"].shift())
    block = new_block.cumsum()  # block number of each window: 1, 1, ..., 2, 2, ...
    block_start = table.groupby(block)["t_ms"].transform("min")
    block_end = table.groupby(block)["t_ms"].transform("max")
    return table[(table["t_ms"] - block_start >= 8000) & (block_end - table["t_ms"] >= 3000)]


def calibrate(table):
    # NEW: shift every session by its own empty-room level, the median of its EMPTY windows.
    # Why: with nobody in the room the features are not the same every day (the noise grows
    # when the signal is weak), so the model learns "how far above the empty room" instead.
    # On the board the same shift is built into the thresholds (tools/presence_calibrate.py).
    table = table.copy()
    for session in table["session"].unique():
        rows = table["session"] == session
        empty_level = table.loc[rows & (table["label"] == 0), FEATURES].median()
        table.loc[rows, FEATURES] = table.loc[rows, FEATURES] - empty_level
    return table
