"""Plot one presence session: the mean amplitude of each frame over time, coloured by label.
For the report, and to check a recording right after it is made.

Run from the project folder:  python tools/presence_plot.py
Change SESSION_FILE to plot another session. The picture goes to results/presence_plot.png.
"""
import os
import matplotlib.pyplot as plt
import presence_features as pf

SESSION_FILE = "data/presence/sample/fake_01.csv"

frames = pf.load_session(SESSION_FILE)
t = (frames["t_ms"] - frames["t_ms"][0]) / 1000  # seconds since the first frame
m = frames[pf.AMP_COLUMNS].values.mean(axis=1)   # m[t], mean amplitude of each frame

plt.figure(figsize=(14, 4))
for label, name, colour in [(0, "EMPTY", "tab:green"), (1, "STILL", "tab:orange"),
                            (2, "MOVING", "tab:red")]:
    rows = frames["label"] == label
    plt.scatter(t[rows], m[rows], marker=".", color=colour, label=name)
plt.xlabel("time (s)")
plt.ylabel("mean amplitude")
plt.title(SESSION_FILE)
plt.legend(loc="best")
plt.grid()

# NEW: the course runs plots in a notebook, where they show under the cell. This is a plain
# script, so plt.savefig (matplotlib docs) writes the plot to a PNG file for the report, and
# os.makedirs (Python standard library) first creates the results folder if it is missing.
os.makedirs("results", exist_ok=True)
plt.savefig("results/presence_plot.png")
print("saved results/presence_plot.png")
