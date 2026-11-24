"""Collect every number the report and the slides quote, from the recordings as they are today.

Run from the project folder:  python tools/presence_numbers.py
After new recordings: run it, then build the report (report/report.typ). It writes results/numbers.json and results/session_plot.png.
Training sessions are every .csv in TRAIN_FOLDER. TEST_FILES are rooms the model never trained
on, listed by hand because some recordings in data/presence/test are not clean enough to score.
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
TEST_FILES = ["data/presence/test/s10_room2.csv", "data/presence/test/s11_room2.csv",
              "data/presence/test/s12_room2.csv"]
PLOT_SESSION = "data/presence/s07_demo.csv"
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
table = trim(raw)
X, y = table[pf.FEATURES].values, table["label"].values

frames = sum(len(pf.load_session(f)) for f in files)
n = int(0.8 * len(files))
train, test = table[table["session"].isin(files[:n])], table[table["session"].isin(files[n:])]

models = {
    "tree_d2": DecisionTreeClassifier(max_depth=2, random_state=0),
    "tree_d3": DecisionTreeClassifier(max_depth=3, random_state=0),
    "tree_d5": DecisionTreeClassifier(max_depth=5, random_state=0),
    "forest": RandomForestClassifier(n_estimators=10, max_depth=5, random_state=0),
    "svm": svm.SVC(),
    "knn": KNeighborsClassifier(n_neighbors=3),
}
BOARD = "tree_d3"  # the tree the board runs (depth 3, see presence/include/presence_model.h)

scores = {}
for name, clf in models.items():
    clf.fit(train[pf.FEATURES].values, train["label"].values)
    pred = clf.predict(test[pf.FEATURES].values)
    true_all, pred_all = [], []
    for f in files:
        others, held = table[table["session"] != f], table[table["session"] == f]
        clf.fit(others[pf.FEATURES].values, others["label"].values)
        true_all += list(held["label"]); pred_all += list(clf.predict(held[pf.FEATURES].values))
    scores[name] = {"accuracy": accuracy_score(test["label"], pred),
                    "f1": f1_score(test["label"], pred, average="macro"),
                    "loso": accuracy_score(true_all, pred_all)}
    if name == BOARD:
        cm = confusion_matrix(test["label"], pred, labels=[0, 1, 2])

# The board tree trained on all sessions, scored on rooms it has not seen.
clf = models[BOARD].fit(X, y)
unseen = []
for f in TEST_FILES:
    if not os.path.exists(f):
        continue
    t = trim(pf.window_table([f]))
    pred = list(clf.predict(t[pf.FEATURES].values))
    unseen.append({"file": os.path.basename(f), "windows": len(t),
                   "raw": accuracy_score(t["label"], pred),
                   "voted": accuracy_score(t["label"], vote(pred))})
total = sum(u["windows"] for u in unseen)
unseen_raw = sum(u["raw"] * u["windows"] for u in unseen) / total if total else None
unseen_voted = sum(u["voted"] * u["windows"] for u in unseen) / total if total else None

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

print(json.dumps({k: numbers[k] for k in ["frames", "windows_used", "test_sessions", "recall", "unseen_raw", "unseen_voted"]}, indent=1))
