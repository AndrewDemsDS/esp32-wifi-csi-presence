"""Calibrate the board's model to the room as it is right now, on the laptop.

Run from the project folder, with the board in place and the room empty:
  mkdir -p data/presence/calib && python tools/capture_wifi.py data/presence/calib/<name>.csv   (2 min, Ctrl+C)
  python tools/presence_calibrate.py data/presence/calib/<name>.csv
  sh tools/ota.sh                                                (send it to the board)

Why: with nobody in the room, the features are not the same every time. The noise of an empty
room depends on the signal strength and on the other Wi-Fi traffic, so one fixed threshold
for EMPTY reads a noisy empty room as STILL. Here every training session is first shifted by
its own empty-room level (its EMPTY block), so the forest learns "how much above the empty
room", and every tree is moved to the empty-room level measured just now.

NEW (not from the labs): the whole calibration. The board code does not change: a tree on
(feature - baseline) is the same tree on the raw feature with every threshold moved up by the
baseline (f - b <= t is f <= t + b), so the result is a normal presence_model.h.
"""
import glob
import sys
import emlearn
# From: deck 14 slide 78, RandomForestRegressor (here the classifier version).
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import export_text
import presence_features as pf

DATA_FOLDER = "data/presence"
HEADER_FILE = "presence/include/presence_model.h"
TREES = 10  # 10 small trees vote
DEPTH = 3   # depth 3 coped best with a calibration minute a few minutes old (2026-11-25)
LABELS = ["EMPTY", "STILL", "MOVING"]

# The training windows, with the first 8 s and the last 3 s of each block dropped (as in
# presence_train.py).
files = sorted(glob.glob(DATA_FOLDER + "/*.csv"))
table = pf.window_table(files)
new_block = (table["label"] != table["label"].shift()) | (table["session"] != table["session"].shift())
block = new_block.cumsum()
block_start = table.groupby(block)["t_ms"].transform("min")
block_end = table.groupby(block)["t_ms"].transform("max")
table = table[(table["t_ms"] - block_start >= 8000) & (block_end - table["t_ms"] >= 3000)].copy()

# Shift each session by the median of its own EMPTY windows.
table = pf.calibrate(table)

model = RandomForestClassifier(n_estimators=TREES, max_depth=DEPTH, random_state=0)
model.fit(table[pf.FEATURES].values, table["label"].values)

# The empty room now: the median of every window in the recording (the label does not matter).
room = pf.session_windows(pf.load_session(sys.argv[1]), keep_mixed=True)
baseline = room[pf.FEATURES].median()
print(len(room), "windows of the empty room, baseline:")
print(baseline.round(3).to_string())

# NEW: scikit-learn keeps the trees in model.estimators_, each one in .tree_. Leaves have
# feature -2, so only the split nodes get their threshold moved.
for estimator in model.estimators_:
    tree = estimator.tree_
    for node in range(tree.node_count):
        if tree.feature[node] >= 0:
            tree.threshold[node] += baseline.iloc[tree.feature[node]]

predicted = model.predict(room[pf.FEATURES].values)
moving_share = (predicted == 2).mean()
print(f"windows of the calibration file read as EMPTY {(predicted == 0).mean():.0%}, "
      f"STILL {(predicted == 1).mean():.0%}, MOVING {moving_share:.0%}")
# The median ignores a short walk past the door, a lot of movement shifts it.
if moving_share > 0.15:
    print("WARNING: over 15 % MOVING. Someone was moving nearby: record again.")

# NEW: emlearn (in the course .venv) writes the forest as C: each tree as plain if/else, and
# presence_model_predict() lets the trees vote. dtype="float" keeps the thresholds as decimals.
emlearn.convert(model, method="inline", dtype="float").save(file=HEADER_FILE, name="presence_model")
rules = export_text(model.estimators_[0], feature_names=pf.FEATURES, class_names=LABELS)
with open(HEADER_FILE) as f:
    code = f.read()
with open(HEADER_FILE, "w") as f:
    f.write("// Made by tools/presence_calibrate.py from " + sys.argv[1] + ", do not edit.\n")
    f.write("// A random forest of " + str(TREES) + " trees, depth " + str(DEPTH) + ", moved to the empty-room level\n")
    f.write("// of that file. features[0..3] = f0..f3, return 0 EMPTY, 1 STILL, 2 MOVING.\n")
    f.write("// The first of the trees as rules:\n")
    for line in rules.splitlines():
        f.write("// " + line + "\n")
    f.write(code)
print("wrote", HEADER_FILE, "- now run: sh tools/ota.sh")
