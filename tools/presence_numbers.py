"""Collect every number the report and the slides quote, from the recordings as they are today.

Run from the project folder:  python tools/presence_numbers.py
After new recordings: run it, then build the report (report/report.typ). It writes results/numbers.json and results/session_plot.png.
Training sessions are every .csv in TRAIN_FOLDER. TEST_FILES are sessions the model never trained
on (room 2 and one demo-room test). Every session is shifted by its own empty-room level first
(presence_features.calibrate), as the board model is (tools/presence_calibrate.py).
"""
import glob
import json
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn import svm
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
import presence_features as pf

TRAIN_FOLDER = "data/presence"
TEST_FILES = ["data/presence/test/s14_room2.csv", "data/presence/test/s15_room2.csv",
              "data/presence/test/s16_room2.csv", "data/presence/test/s17_demo.csv"]
# Empty room with one person walking in the corridor, and one person sitting still 2 m behind
# the board. CALIB_FILE is the empty minute the board model was calibrated on.
CORRIDOR_FILES = ["data/presence/empty/e01.csv", "data/presence/empty/e02.csv"]
CALIB_FILE = "data/presence/empty/e03.csv"
BEHIND_FILE = "data/presence/test/s18_still_behind.csv"
PLOT_SESSION = "data/presence/s11_demo.csv"  # demo room, 2026-11-25, EMPTY then STILL then MOVING
VOTES = 9  # same as VOTES in presence/src/main.cpp
LABELS = ["EMPTY", "STILL", "MOVING"]


def trim(table):
    # Same as presence_train.py: drop the first 8 s and the last 3 s of each block.
    new_block = (table["label"] != table["label"].shift()) | (table["session"] != table["session"].shift())
    block = new_block.cumsum()
    start = table.groupby(block)["t_ms"].transform("min")
    end = table.groupby(block)["t_ms"].transform("max")
    return table[(table["t_ms"] - start >= 8000) & (end - table["t_ms"] >= 3000)]


def vote(predictions):
    # Most common of the last VOTES predictions, as the board does.
    shown = []
    for i in range(len(predictions)):
        last = predictions[max(0, i - VOTES + 1):i + 1]
        shown.append(int(np.bincount(last, minlength=3).argmax()))
    return shown


files = sorted(glob.glob(TRAIN_FOLDER + "/*.csv"))
raw = pf.window_table(files)
uncalibrated = trim(raw)
table = pf.calibrate(uncalibrated)
X, y = table[pf.FEATURES].values, table["label"].values

frames = sum(len(pf.load_session(f)) for f in files)
n = int(0.8 * len(files))
train, test = table[table["session"].isin(files[:n])], table[table["session"].isin(files[n:])]

models = {
    "tree_d2": DecisionTreeClassifier(max_depth=2, random_state=0),
    "tree_d3": DecisionTreeClassifier(max_depth=3, random_state=0),
    "tree_d5": DecisionTreeClassifier(max_depth=5, random_state=0),
    "forest": RandomForestClassifier(n_estimators=10, max_depth=3, random_state=0),
    "svm": svm.SVC(),
    "knn": KNeighborsClassifier(n_neighbors=3),
}
BOARD = "forest"  # the board runs this forest (10 trees, depth 3, see presence/include/presence_model.h)


def board_predict(model, X):
    # The board's C code (emlearn) lets every tree vote once and takes the class with the most
    # votes, the lowest class on a tie. scikit-learn's predict() averages probabilities instead,
    # which differs on a few windows, so the board's numbers are computed the board's way.
    if not hasattr(model, "estimators_"):
        return model.predict(X)
    votes = np.stack([tree.predict(X) for tree in model.estimators_]).astype(int)
    return np.stack([(votes == c).sum(axis=0) for c in range(3)], axis=1).argmax(axis=1)

scores = {}
for name, clf in models.items():
    clf.fit(train[pf.FEATURES].values, train["label"].values)
    pred = board_predict(clf, test[pf.FEATURES].values)
    true_all, pred_all = [], []
    for f in files:
        others, held = table[table["session"] != f], table[table["session"] == f]
        clf.fit(others[pf.FEATURES].values, others["label"].values)
        true_all += list(held["label"]); pred_all += list(board_predict(clf, held[pf.FEATURES].values))
    scores[name] = {"accuracy": accuracy_score(test["label"], pred),
                    "f1": f1_score(test["label"], pred, average="macro"),
                    "loso": accuracy_score(true_all, pred_all)}
    if name == BOARD:
        cm = confusion_matrix(test["label"], pred, labels=[0, 1, 2])



def loso_voted(tab, scored=None):
    # Leave one session out with the board model, scored after the vote: overall and per class.
    # scored: only these sessions count (all of them when None).
    hits, totals = np.zeros(3), np.zeros(3)
    for f in (scored or files):
        others, held = tab[tab["session"] != f], tab[tab["session"] == f]
        model = RandomForestClassifier(n_estimators=10, max_depth=3, random_state=0)
        model.fit(others[pf.FEATURES].values, others["label"].values)
        shown = np.array(vote(list(board_predict(model, held[pf.FEATURES].values))))
        for c in range(3):
            hits[c] += (shown[held["label"].values == c] == c).sum()
            totals[c] += (held["label"].values == c).sum()
    return {"accuracy": float(hits.sum() / totals.sum()), "recall": (hits / totals).tolist()}


# What the calibration gains: the same forest on raw and on calibrated features.
calibration_gain = {"raw": loso_voted(uncalibrated), "calibrated": loso_voted(table)}
# The same, counting only the sessions recorded in the demo room on 2026-11-25 (s08 to s13).
DEMO_DAY = [f for f in files if "demo" in f and "s07" not in f]
calibration_gain_demo = {"raw": loso_voted(uncalibrated, DEMO_DAY), "calibrated": loso_voted(table, DEMO_DAY)}

# The board forest trained on all sessions, scored on sessions it has not seen. Each test session
# is shifted by its own EMPTY block, as a calibration minute in that room would do.
clf = models[BOARD].fit(X, y)
unseen = []
for f in TEST_FILES:
    if not os.path.exists(f):
        continue
    t = pf.calibrate(trim(pf.window_table([f])))
    pred = list(board_predict(clf, t[pf.FEATURES].values))
    unseen.append({"file": os.path.basename(f), "windows": len(t),
                   "raw": accuracy_score(t["label"], pred),
                   "voted": accuracy_score(t["label"], vote(pred))})
# The same tree without calibration, on the same sessions, for comparison.
plain = RandomForestClassifier(n_estimators=10, max_depth=3, random_state=0).fit(uncalibrated[pf.FEATURES].values, y)
plain_hits = 0
for u, f in zip(unseen, TEST_FILES):
    t = trim(pf.window_table([f]))
    right = (np.array(vote(list(board_predict(plain, t[pf.FEATURES].values)))) == t["label"].values).sum()
    u["voted_uncalibrated"] = float(right / len(t))
    plain_hits += right
total = sum(u["windows"] for u in unseen)
unseen_voted_uncalibrated = float(plain_hits / total)
unseen_raw = sum(u["raw"] * u["windows"] for u in unseen) / total if total else None
unseen_voted = sum(u["voted"] * u["windows"] for u in unseen) / total if total else None

# The two experiments, with the board model as calibrated on CALIB_FILE.
baseline = pf.session_windows(pf.load_session(CALIB_FILE), keep_mixed=True)[pf.FEATURES].median()


def shown_share(path):
    # Share of the screen time (after the vote) for each class, label column ignored.
    w = pf.session_windows(pf.load_session(path), keep_mixed=True)
    w = w[w["t_ms"] - w["t_ms"].iloc[0] >= 5000]  # the first 5 s settle
    shown = np.array(vote(list(board_predict(clf, (w[pf.FEATURES] - baseline).values))))
    return [float((shown == c).mean()) for c in range(3)]


corridor = [shown_share(f) for f in CORRIDOR_FILES]
behind = shown_share(BEHIND_FILE)

# Why the empty room differs: its noise (f1 of the EMPTY windows) against the signal strength.
empty_f1, empty_rssi = [], []
for f in files + TEST_FILES:
    fr = pf.load_session(f)
    w = pf.session_windows(fr)
    empty_f1.append(float(w.loc[w["label"] == 0, "f1_sc_std"].median()))
    empty_rssi.append(float(fr.loc[fr["label"] == 0, "rssi"].mean()))
rssi_corr = float(np.corrcoef(empty_rssi, empty_f1)[0, 1])


numbers = {
    "sessions": [os.path.basename(f) for f in files],
    "frames": frames,
    "minutes": round(frames / 19 / 60, 1),
    "windows_all": len(raw), "windows_used": len(table),
    "windows_per_class": [int((table["label"] == i).sum()) for i in range(3)],
    "test_sessions": [os.path.basename(f) for f in files[n:]],
    "models": scores, "board_model": BOARD,
    "confusion": cm.tolist(),
    "recall": [float(cm[i, i] / cm[i].sum()) for i in range(3)],
    "unseen": unseen, "unseen_raw": unseen_raw, "unseen_voted": unseen_voted,
    "calibration_gain": calibration_gain, "calibration_gain_demo": calibration_gain_demo,
    "unseen_voted_uncalibrated": unseen_voted_uncalibrated,
    "corridor_shown": corridor, "behind_shown": behind,
    "empty_f1": empty_f1, "empty_rssi": empty_rssi, "rssi_corr": rssi_corr,
    "rssi_demo_today": float(np.mean([r for f, r in zip(files + TEST_FILES, empty_rssi) if "demo" in f and "s07" not in f])),
}
os.makedirs("results", exist_ok=True)
with open("results/numbers.json", "w") as out:
    json.dump(numbers, out, indent=1)

# One session as a picture: the mean amplitude of each frame, coloured by what the person did.
fr = pf.load_session(PLOT_SESSION)
t = (fr["t_ms"] - fr["t_ms"][0]) / 1000
m = fr[pf.AMP_COLUMNS].values.mean(axis=1)
plt.figure(figsize=(7, 3.4))
for label, name, colour in [(0, "EMPTY", "tab:blue"), (1, "STILL", "tab:orange"), (2, "MOVING", "tab:green")]:
    rows = fr["label"] == label
    plt.scatter(t[rows], m[rows], marker=".", s=4, color=colour, label=name)
plt.xlabel("time (s)"); plt.ylabel("mean amplitude"); plt.legend(loc="upper right", markerscale=4)
plt.grid(alpha=0.3); plt.tight_layout()
plt.savefig("results/session_plot.png", dpi=200)

print(json.dumps({k: numbers[k] for k in ["frames", "windows_used", "test_sessions", "recall", "unseen_raw",
                                           "unseen_voted", "calibration_gain", "corridor_shown", "behind_shown",
                                           "rssi_corr"]}, indent=1))
