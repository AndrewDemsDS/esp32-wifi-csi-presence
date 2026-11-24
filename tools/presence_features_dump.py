"""Print the features of one session, one line per window, to compare with the board.

Run from the project folder:  python tools/presence_features_dump.py > results/features_pc.csv
Change SESSION_FILE to the session the board was running on.

The board prints a "# P,t_ms,f0,f1,f2,f3,pred" line for every window, also the ones that mix two
labels, so every window is printed here too (label -1 for a mixed window).
The last digits can differ: the board uses float32, the PC float64.
"""
import presence_features as pf

SESSION_FILE = "data/presence/sample/fake_01.csv"

table = pf.session_windows(pf.load_session(SESSION_FILE), keep_mixed=True)
print("window,t_ms,f0,f1,f2,f3,label")
for i in range(len(table)):
    row = table.iloc[i]
    print(f"{i},{row['t_ms']:.0f},{row['f0_motion']:.6f},{row['f1_sc_std']:.6f},"
          f"{row['f2_rssi_std']:.6f},{row['f3_jump']:.6f},{row['label']:.0f}")
