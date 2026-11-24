"""Compare models for EMPTY / STILL / MOVING and export the best one for the board.

Run from the project folder:  python tools/presence_train.py
Set DATA_FOLDER to "data/presence" for the real recordings, and EXPORT = True to write the
model to presence/include/presence_model.h. The scores go to results/presence_models.csv.
"From: deck N slide M" = the Blackboard slides "EPL428 - N ....pdf", page M.
"""
import glob
import os
import pandas as pd
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.ensemble import RandomForestClassifier
from sklearn import svm
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
import emlearn
import presence_features as pf

DATA_FOLDER = "data/presence"  # real sessions, "data/presence/sample" for the fake ones
EXPORT = False                        # True: also write the best model for the board
HEADER_FILE = "presence/include/presence_model.h"
LABELS = ["EMPTY", "STILL", "MOVING"]

# NEW: glob.glob (Python standard library) lists every .csv file in the folder, so a new
# recording is picked up without typing its name. The course hard-codes one file name instead.
files = sorted(glob.glob(DATA_FOLDER + "/*.csv"))
table = pf.window_table(files)
print(len(files), "sessions,", len(table), "windows (windows that mix two labels dropped)")

# NEW: also drop the first 8 s and the last 3 s of each block (one label in one session).
# In those seconds the person is still walking out or sitting down, so the label is wrong.
new_block = (table["label"] != table["label"].shift()) | (table["session"] != table["session"].shift())
block = new_block.cumsum()  # block number of each window: 1, 1, ..., 2, 2, ...
block_start = table.groupby(block)["t_ms"].transform("min")
block_end = table.groupby(block)["t_ms"].transform("max")
table = table[(table["t_ms"] - block_start >= 8000) & (block_end - table["t_ms"] >= 3000)]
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
    "forest": RandomForestClassifier(n_estimators=10, max_depth=5, random_state=0),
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

if EXPORT:
    # Train the best model again on all windows, then write it as C code for the board.
    model = models[best_name]
    model.fit(table[pf.FEATURES].values, table["label"].values)
    # NEW: emlearn (in the course .venv, the course only uses its MicroPython build). The CSI
    # code needs esp_wifi in C, so the model must be C too, and emlearn writes it as a header.
    # method="inline" writes each tree as plain if/else code. dtype="float" keeps the
    # thresholds as decimals (the default rounds them to whole numbers, and the features are
    # small decimals like 0.4). The header has
    # int32_t presence_model_predict(const float *features, int32_t features_length).
    emlearn.convert(model, method="inline", dtype="float").save(file=HEADER_FILE, name="presence_model")
    if best_name.startswith("tree"):
        # NEW: export_text (scikit-learn) writes the same tree as readable rules. They go on
        # top of the header, so the numbers in the C code have names and an explanation.
        rules = export_text(model, feature_names=pf.FEATURES, class_names=LABELS)
        with open(HEADER_FILE) as f:
            code = f.read()
        with open(HEADER_FILE, "w") as f:
            f.write("// Made by tools/presence_train.py, do not edit. The numbers are thresholds the\n")
            f.write("// decision tree learned from the recorded sessions. features[0..3] = f0..f3,\n")
            f.write("// return 0 EMPTY, 1 STILL, 2 MOVING. The same tree as rules:\n")
            for line in rules.splitlines():
                f.write("// " + line + "\n")
            f.write(code)
    print("exported", best_name, "to", HEADER_FILE)
