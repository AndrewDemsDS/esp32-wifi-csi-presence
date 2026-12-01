"""Compare models for EMPTY / STILL / MOVING on the recorded sessions.

Run from the project folder:  python tools/presence_train.py
Set DATA_FOLDER to "data/presence" for the real recordings. The scores go to
results/presence_models.csv. At the end the random forest is trained on every session and
written as C for the board (presence/include/presence_model.h). Then: sh tools/ota.sh
"From: deck N slide M" = the Blackboard slides "EPL428 - N ....pdf", page M.
"""
import glob
import os
import pandas as pd
import emlearn
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.ensemble import RandomForestClassifier
from sklearn import svm
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
import presence_features as pf

DATA_FOLDER = "data/presence"  # real sessions, "data/presence/sample" for the fake ones

# NEW: glob.glob (Python standard library) lists every .csv file in the folder, so a new
# recording is picked up without typing its name. The course hard-codes one file name instead.
files = sorted(glob.glob(DATA_FOLDER + "/*.csv"))
table = pf.window_table(files)
print(len(files), "sessions,", len(table), "windows (windows that mix two labels dropped)")

table = pf.trim(table)  # drop the first 8 s and the last 3 s of each block
print(len(table), "windows after dropping the start and end of each block")

# Train/test split, 80/20. From: deck 15 slide 7, train_test_split(X, y, test_size=0.2).
# NEW: the split is over the session files, not train_test_split over the windows: windows
# of one session overlap, so a random split puts near copies in train and test.
n = int(0.8 * len(files))
train = table[table["session"].isin(files[:n])]
test = table[table["session"].isin(files[n:])]
assert len(train) > 0, "record at least 2 sessions"
X_train, y_train = train[pf.FEATURES].values, train["label"].values
X_test, y_test = test[pf.FEATURES].values, test["label"].values
print("test sessions:", files[n:])

# emlearn can put only the tree models on the board. random_state=0: same result every run.
models = {
    # NEW: single decision trees (not on the slides): one tree of the forest below.
    "tree_d2": DecisionTreeClassifier(max_depth=2, random_state=0),
    "tree_d3": DecisionTreeClassifier(max_depth=3, random_state=0),
    "tree_d5": DecisionTreeClassifier(max_depth=5, random_state=0),
    # From: deck 14 slide 78, RandomForestRegressor (here the classifier version).
    "forest": RandomForestClassifier(n_estimators=10, max_depth=3, random_state=0),
    "svm": svm.SVC(),                           # From: deck 15 slide 7
    "knn": KNeighborsClassifier(n_neighbors=3),  # From: deck 15 slide 53
}
BOARD_MODELS = ["tree_d2", "tree_d3", "tree_d5", "forest"]

results = []
best_name = ""
best_score = -1
for name in models:
    clf = models[name]
    # From: deck 15 slide 7 (fit, predict, accuracy_score) and slides 8 and 90 (F1 score).
    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred, average="macro")  # macro: the mean F1 of the 3 classes

    # NEW: leave one session out: every session is the test set once. Fairer than one
    # split with few sessions.
    y_true_all, y_pred_all = [], []
    for f in files:
        others = table[table["session"] != f]
        held_out = table[table["session"] == f]
        clf.fit(others[pf.FEATURES].values, others["label"].values)
        y_true_all += list(held_out["label"].values)
        y_pred_all += list(clf.predict(held_out[pf.FEATURES].values))
    loso = accuracy_score(y_true_all, y_pred_all)

    print(f"\n{name}: Accuracy: {accuracy:.2f}, F1: {f1:.2f}, leave-one-session-out: {loso:.2f}")
    # NEW: confusion_matrix (scikit-learn, not on the slides) shows which classes get mixed up.
    print("rows: true EMPTY, STILL, MOVING. columns: predicted")
    print(confusion_matrix(y_test, y_pred, labels=[0, 1, 2]))
    results.append([name, accuracy, f1, loso])
    if name in BOARD_MODELS and loso > best_score:
        best_name = name
        best_score = loso

os.makedirs("results", exist_ok=True)
pd.DataFrame(results, columns=["model", "accuracy", "f1", "loso_accuracy"]).to_csv(
    "results/presence_models.csv", index=False)
print("\nbest board model by leave-one-session-out:", best_name)

# The board model: the forest, trained on every session.
# NEW: emlearn (in the course .venv) writes it as C: each tree as plain if/else, and
# presence_model_predict() lets the trees vote. dtype="float" keeps the thresholds as decimals.
HEADER_FILE = "presence/include/presence_model.h"
board = RandomForestClassifier(n_estimators=10, max_depth=3, random_state=0)
board.fit(table[pf.FEATURES].values, table["label"].values)
emlearn.convert(board, method="inline", dtype="float").save(file=HEADER_FILE, name="presence_model")
rules = export_text(board.estimators_[0], feature_names=pf.FEATURES, class_names=["EMPTY", "STILL", "MOVING"])
with open(HEADER_FILE) as f:
    code = f.read()
with open(HEADER_FILE, "w") as f:
    f.write("// Made by tools/presence_train.py from " + str(len(files)) + " sessions, do not edit.\n")
    f.write("// A random forest of 10 trees, depth 3. features[0..3] = f0..f3, return 0 EMPTY, 1 STILL, 2 MOVING.\n")
    f.write("// The first of the trees as rules:\n")
    for line in rules.splitlines():
        f.write("// " + line + "\n")
    f.write(code)
print("wrote", HEADER_FILE, "- now run: sh tools/ota.sh")
