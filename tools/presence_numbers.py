"""Collect every number the report and the slides quote, from the recordings as they are today.

Run from the project folder:  python tools/presence_numbers.py
After new recordings: run it, then build the report (report/report.typ). It writes results/numbers.json and results/session_plot.png.
Training sessions are every .csv in TRAIN_FOLDER. TEST_FILES are sessions the model never trained
on (room 2 and one demo-room test).
"""
import glob
import json
import os
import numpy as np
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
# the board.
CORRIDOR_FILES = ["data/presence/empty/e01.csv", "data/presence/empty/e02.csv", "data/presence/empty/e03.csv"]
BEHIND_FILE = "data/presence/test/s18_still_behind.csv"
PLOT_SESSION = "data/presence/s11_demo.csv"  # demo room, 2026-11-25, EMPTY then STILL then MOVING
VOTES = 9  # same as VOTES in presence/src/main.cpp


def vote(predictions):
    # Most common of the last VOTES predictions, as the board does.
    shown = []
    for i in range(len(predictions)):
        last = predictions[max(0, i - VOTES + 1):i + 1]
        shown.append(int(np.bincount(last, minlength=3).argmax()))
    return shown


files = sorted(glob.glob(TRAIN_FOLDER + "/*.csv"))
raw = pf.window_table(files)
table = pf.trim(raw)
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
        # The same held-out sessions as the screen shows them, after the vote in each session.
        sessions = test["session"].values
        shown = np.concatenate([vote(list(pred[sessions == f])) for f in files[n:]])
        heldout_voted = float((shown == test["label"].values).mean())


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


# Leave one session out with the vote, over all sessions and over the demo-room sessions
# of 2026-11-25 (s08 to s13).
DEMO_DAY = [f for f in files if "demo" in f and "s07" not in f]
loso_shown = loso_voted(table)
loso_shown_demo = loso_voted(table, DEMO_DAY)

# The board forest trained on all sessions, scored on sessions it has not seen.
clf = models[BOARD].fit(X, y)
unseen = []
for f in TEST_FILES:
    t = pf.trim(pf.window_table([f]))
    pred = list(board_predict(clf, t[pf.FEATURES].values))
    unseen.append({"file": os.path.basename(f), "windows": len(t),
                   "raw": accuracy_score(t["label"], pred),
                   "voted": accuracy_score(t["label"], vote(pred))})
room2 = [u for u in unseen if "room2" in u["file"]]
room2_voted = sum(u["voted"] * u["windows"] for u in room2) / sum(u["windows"] for u in room2)


def shown_share(path):
    # Share of the screen time (after the vote) for each class, label column ignored.
    w = pf.session_windows(pf.load_session(path), keep_mixed=True)
    w = w[w["t_ms"] - w["t_ms"].iloc[0] >= 5000]  # the first 5 s settle
    shown = np.array(vote(list(board_predict(clf, w[pf.FEATURES].values))))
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
    "heldout_voted": heldout_voted, "loso_shown": loso_shown, "loso_shown_demo": loso_shown_demo,
    "unseen": unseen, "room2_voted": room2_voted,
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

print(json.dumps({k: numbers[k] for k in ["frames", "windows_used", "test_sessions", "recall", "heldout_voted",
                                           "loso_shown", "loso_shown_demo", "unseen", "room2_voted",
                                           "corridor_shown", "behind_shown",
                                           "rssi_corr"]}, indent=1))
