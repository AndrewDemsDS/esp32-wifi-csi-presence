// Numbers come from results/numbers.json (tools/presence_numbers.py). Build: typst compile --root . report/report.typ
#let N = json("../results/numbers.json")
#let pct(x) = str(calc.round(x * 100)) + " %"
#let board = N.models.at(N.board_model)
#let names = ("tree_d2": "Decision tree, depth 2", "tree_d3": "Decision tree, depth 3 (on the board)",
  "tree_d5": "Decision tree, depth 5", "forest": "Random forest, 10 trees", "svm": "SVM (SVC)", "knn": "k-NN, k = 3")
#let home = N.sessions.filter(s => s.contains("home")).len()

#set page(paper: "a4", margin: (x: 2.2cm, y: 2cm), numbering: "1")
#set text(font: "Libertinus Serif", size: 10.5pt)
#set par(justify: true, leading: 0.6em)
#show heading: set block(above: 1.2em, below: 0.6em)
#set table(stroke: 0.5pt + luma(150), inset: 5pt)

#align(center)[
  #text(17pt, weight: "bold")[Wi-Fi presence sensing on an ESP32-S3] \
  EPL428 IoT Programming, project report, University of Cyprus, fall 2026
]

= Goal

The project shows on the board's own screen whether a room is EMPTY, has someone STILL (sitting)
or has someone MOVING (walking), with no camera and nothing worn on the body. It uses one LilyGO
T-Beam Supreme (ESP32-S3) and nothing else. The idea: a person between the board and the router
changes the Wi-Fi channel, and the chip reports that change as channel state information (CSI).

Following the course plan, I recorded my own timestamped dataset, compared six models on data
the models had not seen, and ran the best one live on the board. Code and data are in the
GitHub repository.

= Data collection

The board joins a Wi-Fi hotspot on the laptop (2.4 GHz, WPA2) and sends 20 pings a second to it.
Each reply gives one CSI frame: the amplitude of 64 subcarriers (sub-frequencies of the channel)
and the RSSI (signal strength). The firmware is C++ on the Arduino core with PlatformIO, as in the
labs. CSI is not available from stock MicroPython. The laptop and board are 2 to 3 m apart.

The person presses the BOOT button to change the label (EMPTY, STILL, MOVING) shown on the screen,
and the label is saved with every frame. A session is about three minutes with one block of each
class. The dataset has #N.sessions.len() sessions (#home at home, #(N.sessions.len() - home) in the demo room),
#N.frames frames at about 19 per second (#N.minutes minutes). Each row of the CSV file is
`t_ms, rssi, label, a0 ... a63`.

#figure(image("../results/session_plot.png", width: 100%),
  caption: [Mean amplitude of each frame in one session. Walking spreads the amplitude, an empty room
  stays steady, sitting shows a slow drift.])

= Features and labelling

The frames are cut into windows of 20 frames (about 1 s), a new window every 10 frames. Each window
gives four features, the same ones on the PC (Python) and on the board (C): f0 the spread of the
mean amplitude, f1 the mean spread of each subcarrier, f2 the spread of the RSSI, f3 the mean
absolute change of the mean amplitude from one frame to the next. A live run on the board matched the
Python values within 1e-6. Windows that mix two labels are dropped. I also drop the first 8 s and
the last 3 s of each block, because the person is still walking out or sitting down there.
This leaves #N.windows_used windows: #N.windows_per_class.at(0) EMPTY, #N.windows_per_class.at(1) STILL and
#N.windows_per_class.at(2) MOVING.

= Models and results

I compared the models from lectures 14 and 15 (random forest, SVM, k-NN) with single decision
trees. The split is by whole sessions: the last #N.test_sessions.len() sessions (#N.test_sessions.join(", "))
are the test set, the rest train. A random split of windows would put near copies of the
same moment in train and test. As a second check, leave-one-session-out uses every session as the
test set once.

#figure(
  table(columns: (auto, 1fr, 1fr, 1fr), align: (left, right, right, right),
    table.header[*Model*][*Accuracy*][*F1 (macro)*][*Leave one session out*],
    ..N.models.pairs().map(((k, v)) => (names.at(k), pct(v.accuracy), pct(v.f1), pct(v.loso))).flatten()),
  caption: [Model comparison on sessions not used for training.])

== Why a decision tree

A decision tree is not in the lecture slides, so here is why I chose it over the models we were
taught. It is one tree of the random forest from lecture 14, which is many trees voting.

+ *It has to run on the board.* The prediction runs inside the C++ firmware on the ESP32-S3 every
  0.5 s. emlearn writes a tree as a C header of plain if/else tests: no library, no stored data.
  k-NN would have to keep the training windows on the board and measure the distance to all of
  them each time. An SVM would need its support vectors and kernel maths in C.
+ *It is as accurate as the taught models.* The tree is within a few points of the others, and the
  depth-3 tree is among the best on leave-one-session-out (#pct(board.loso)), above the SVM
  (#pct(N.models.svm.loso)), the forest (#pct(N.models.forest.loso)) and k-NN (#pct(N.models.knn.loso)). The
  differences between the top models are small with only #N.sessions.len() sessions, so I do not claim a tree is
  better, only that it loses nothing.
+ *I can read it and explain it.* The rules are printed at the top of `presence_model.h`. In
  words: a steady RSSI and a small spread across the subcarriers means EMPTY, a large spread of both
  means MOVING, and in between the frame-to-frame change separates STILL from EMPTY. These
  tests match what a person does to the channel, and a neural network or an SVM would not
  give me rules to check.

The depth is the one setting. Depth 5 fits the training sessions more closely but drops to
#pct(N.models.tree_d5.loso) on leave-one-session-out, so it learns the sessions and not the people.
Depth 2 scores about the same as depth 3 on the two test sessions, and I took depth 3 because it
scores best or near best on leave-one-session-out, which uses every session as a test set. The board tree is trained on all
sessions and exported with emlearn.

#figure(
  table(columns: 4, align: center,
    table.header[*true \\ predicted*][*EMPTY*][*STILL*][*MOVING*],
    ..range(3).map(i => (([EMPTY], [STILL], [MOVING]).at(i), ..N.confusion.at(i).map(str))).flatten()),
  caption: [Confusion matrix of the depth-3 tree on the test sessions. Recall: EMPTY
  #pct(N.recall.at(0)), STILL #pct(N.recall.at(1)), MOVING #pct(N.recall.at(2)).])

MOVING and EMPTY are found well. STILL is the weak class: a person sitting barely changes the channel,
so those windows are often called EMPTY or MOVING.

== A room the model never saw

The tree trained on all sessions was also scored on #N.unseen.len() recordings from another room
(#N.unseen.map(u => u.file).join(", ")), #N.unseen.map(u => u.windows).sum() windows in total:
#pct(N.unseen_raw) correct for single predictions. A single prediction (every 0.5 s) can be wrong,
so the board shows the most common class of its last 9 predictions. This lifts the score to
#pct(N.unseen_voted). A short calibration session in the room, added to the training data, helps further.

= On the board

The board computes the four features of every window, calls the tree and shows the voted class
on the SH1106 screen together with the BOOT label, the frame count, the RSSI and the motion
feature. It joins the hotspot again by itself about 9 s after a hotspot restart.

= Limits

- Few sessions (#N.sessions.len()), and the model learns the path between the board and the router. A new room or a moved board needs a short
  recording and retraining.
- A cable or metal object next to the board changes the amplitude by itself and was seen as false movement.
- STILL stays the hardest class. More data and more windows per person would help most.
- Pre-trained models and public datasets were not used for training. A public ESP32 CSI set was
  tried as extra data and lowered the score, so it is left out.

= Reproduce

```
sh tools/hotspot.sh                      # laptop hotspot the board joins
python tools/capture_wifi.py ...         # record a session to data/presence/
python tools/presence_train.py           # compare models (EXPORT = True: board model)
python tools/presence_numbers.py         # numbers and plot for this report
typst compile --root . report/report.typ   # this report
```

= AI assistance

AI assistance was used to plan the project and draft parts of the code and this report. All code and
text are reviewed and explained by the author.
