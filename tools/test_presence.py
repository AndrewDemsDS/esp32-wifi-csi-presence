"""Checks for the presence PC tools, with plain asserts (an AssertionError means a failure).

Run from the project folder, after python tools/presence_make_fake.py:
  python tools/test_presence.py
"""
import os
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import emlearn
import presence_features as pf

SAMPLE = ["data/presence/sample/fake_0" + str(i) + ".csv" for i in range(1, 6)]


def test_features_by_hand():
    # 20 frames. Subcarriers 0..31 stay at 5, subcarriers 32..63 go 0, 4, 0, 4, ...
    # m[t] = 2.5 on even frames and 4.5 on odd frames.
    #   f0: m is 1 away from its mean 3.5 every time, so std = 1
    #   f1: std 0 for the first 32 subcarriers and 2 for the others, mean 1
    #   f3: every step changes m by 2, so the mean jump is 2
    # RSSI: -50 for 10 frames, -54 for 10 frames: mean -52, std 2
    # The population std (divide by 20) gives exactly these numbers. Dividing by 19 would not.
    amps = np.full((20, 64), 5.0)
    amps[:, 32:] = np.array([0, 4] * 10)[:, None]
    rssi = np.array([-50.0] * 10 + [-54.0] * 10)
    f0, f1, f2, f3 = pf.window_features(amps, rssi)
    assert abs(f0 - 1) < 1e-12 and abs(f1 - 1) < 1e-12, (f0, f1)
    assert abs(f2 - 2) < 1e-12 and abs(f3 - 2) < 1e-12, (f2, f3)
    assert pf.window_features(np.full((20, 64), 7.0), np.full(20, -60.0)) == [0, 0, 0, 0]


def test_hop_and_transitions():
    # 50 frames, label 0 for frames 0..24 and 1 for frames 25..49.
    # Windows start at 0, 10, 20, 30. The ones at 10 and 20 mix the two labels.
    np.random.seed(1)
    frames = pd.DataFrame(np.random.randint(0, 50, (50, 64)), columns=pf.AMP_COLUMNS)
    frames["t_ms"] = np.arange(50) * 50
    frames["rssi"] = np.random.randint(-60, -50, 50)
    frames["label"] = [0] * 25 + [1] * 25

    every = pf.session_windows(frames, keep_mixed=True)
    assert list(every["label"]) == [0, -1, -1, 1]
    assert list(every["t_ms"]) == [19 * 50, 29 * 50, 39 * 50, 49 * 50]  # last frame of each
    kept = pf.session_windows(frames)
    assert list(kept["label"]) == [0, 1]
    assert list(kept.columns) == ["t_ms"] + pf.FEATURES + ["label"]

    # The second window is computed from frames 10..29.
    amps = frames[pf.AMP_COLUMNS].values[10:30].astype(float)
    rssi = frames["rssi"].values[10:30].astype(float)
    assert np.allclose(every[pf.FEATURES].values[1], pf.window_features(amps, rssi))
    assert len(pf.session_windows(frames[:49], keep_mixed=True)) == 3  # 49 frames: 3 windows


def test_load_skips_comments():
    # The fake files start with a # line, like the board's messages.
    frames = pf.load_session(SAMPLE[0])
    assert list(frames.columns) == ["t_ms", "rssi", "label"] + pf.AMP_COLUMNS
    assert frames["t_ms"][0] == 5000


def test_train_and_export():
    # Train on 4 fake sessions, test on the 5th, then export and check the C code.
    train = pf.window_table(SAMPLE[:4])
    test = pf.window_table(SAMPLE[4:])
    model = RandomForestClassifier(n_estimators=10, max_depth=5, random_state=0)
    model.fit(train[pf.FEATURES].values, train["label"].values)
    accuracy = np.mean(model.predict(test[pf.FEATURES].values) == test["label"].values)
    print("forest test accuracy on fake data:", accuracy)
    assert accuracy >= 0.9, accuracy

    # Export to a test file, so the firmware header stays as it is.
    os.makedirs("results", exist_ok=True)
    c_model = emlearn.convert(model, method="inline", dtype="float")
    c_model.save(file="results/test_model.h", name="presence_model")
    with open("results/test_model.h") as f:
        code = f.read()
    assert "int32_t presence_model_predict(const float *features, int32_t features_length)" in code

    # NEW: emlearn compiles the C model on the PC and runs it, to check it gives the same class
    # as scikit-learn (needs a C compiler). It builds in a folder ./tmp, so os.chdir (Python
    # standard library) moves into results/ first, to keep that folder out of the project.
    os.chdir("results")
    c_pred = c_model.predict(test[pf.FEATURES].values.astype(np.float32))
    os.chdir("..")
    same = np.mean(c_pred == model.predict(test[pf.FEATURES].values))
    print("C model agrees with scikit-learn on", same, "of the test windows")
    assert same >= 0.99, same  # a feature exactly on a threshold may land on the other side


test_features_by_hand()
test_hop_and_transitions()
test_load_skips_comments()
test_train_and_export()
print("all tests passed")
