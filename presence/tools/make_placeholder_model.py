# Write a placeholder presence/include/presence_model.h so the firmware builds before real
# data exists. Run from the repo root with the course venv:
#     python presence/tools/make_placeholder_model.py
# tools/presence_train.py --export replaces it with the model trained on recorded data.
# Feature order (presence/include/csi_features.h): motion, sc_std, rssi_std, jump.
import numpy as np
# NEW: scikit-learn decision tree. Lecture 13 named scikit-learn for the next class, but no
# course code trains a classifier. It follows the same fit/predict pattern as the statsmodels
# models in the slides.
from sklearn.tree import DecisionTreeClassifier
# NEW: emlearn turns the tree into C code. The course only provides emlearn_trees.mpy for
# MicroPython, but CSI can only be read in C, so the model has to be C too.
import emlearn

np.random.seed(0)  # for reproducibility

# Made-up typical feature values: EMPTY is calm, STILL a bit more, MOVING a lot.
centres = np.array([
    [0.2, 0.5, 0.3, 0.15],  # 0 EMPTY
    [0.8, 1.5, 0.8, 0.5],   # 1 STILL
    [3.0, 4.0, 2.0, 2.0],   # 2 MOVING
])
X = []
y = []
for label in range(3):
    for i in range(20):
        X.append(centres[label] * np.random.uniform(0.8, 1.2, size=4))
        y.append(label)
X = np.array(X, dtype=np.float32)
y = np.array(y)

model = DecisionTreeClassifier(max_depth=3, random_state=0)
model.fit(X, y)
print(f"training accuracy: {np.mean(model.predict(X) == y):.2f}")

# dtype='float' makes the C function take float features. Without it emlearn uses int16_t and
# rounds every threshold to a whole number, which breaks features below 1.
c_model = emlearn.convert(model, method='inline', dtype='float')
c_model.save(file='presence/include/presence_model.h', name='presence_model')
print("saved presence/include/presence_model.h")
