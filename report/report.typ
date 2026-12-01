// Numbers come from results/numbers.json (tools/presence_numbers.py). Build: typst compile --root . report/report.typ
#let N = json("../results/numbers.json")
#let pct(x) = str(calc.round(x * 100)) + " %"
#let board = N.models.at(N.board_model)
#let names = ("tree_d2": "Decision tree, depth 2", "tree_d3": "Decision tree, depth 3",
  "tree_d5": "Decision tree, depth 5", "forest": "Random forest, 10 trees of depth 3 (on the board)",
  "svm": "SVM (SVC)", "knn": "k-NN, k = 3")
#let home = N.sessions.filter(s => s.contains("home")).len()
#let gain = N.calibration_gain
#let num(x, d: 2) = str(calc.round(x, digits: d))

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

The project shows on the board's own screen whether the area between the board and the laptop
is EMPTY, has someone STILL (sitting) or has someone MOVING (walking), with no camera and nothing
worn on the body. It uses one LilyGO T-Beam Supreme (ESP32-S3) and the laptop's Wi-Fi hotspot.
The idea: a person near the path between the laptop and the board changes the Wi-Fi channel, and
the chip reports that change as channel state information (CSI).

EMPTY means nobody in that sensing zone. A person sitting still off to the side does not change
the path, so the board shows EMPTY for them too. Movement changes the channel much more and is
seen further away, even through a wall (see the two tests at the end of the results).

Following the course plan, I recorded my own timestamped dataset, compared six models on data
the models had not seen, and ran the best one live on the board. Code and data are in the
GitHub repository.

= Data collection

The board joins a Wi-Fi hotspot on the laptop (2.4 GHz, WPA2) and sends 20 pings a second to it.
Each reply gives one CSI frame: the amplitude of 64 subcarriers (sub-frequencies of the channel)
and the RSSI (signal strength). The firmware is C++ on the Arduino core with PlatformIO, as in the
labs. CSI is not available from stock MicroPython. The laptop and board are 2 to 3 m apart. A new
model reaches the board over the hotspot with ArduinoOTA, so the board can stay on its charger.

The person presses the BOOT button to change the label (EMPTY, STILL, MOVING) shown on the screen,
and the label is saved with every frame. A session is about three minutes with one block of each
class. The training set has #N.sessions.len() sessions (#home at home, #(N.sessions.len() - home) in the demo room),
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

== Calibration to the empty room

With nobody in the room, the features are not the same in every session. The subcarrier spread f1
of an empty room ranged from #num(calc.min(..N.empty_f1)) to #num(calc.max(..N.empty_f1)), and it follows the signal
strength: across the #N.empty_f1.len() labelled sessions the correlation between the RSSI and the
empty-room f1 is #num(N.rssi_corr). A weak signal is noisier. In the demo room the board receives the
laptop at about #str(calc.round(N.rssi_demo_today)) dBm, the weakest of all sessions, and there a fixed
threshold read the empty room as STILL. The hotspot also has to share channel 1 with the university
Wi-Fi, which adds traffic, though I did not test this.

So every session is shifted by its own empty-room level, the median of its EMPTY windows, and
the model learns "how far above the empty room". Before use, I record one minute of the empty
room, and `tools/presence_calibrate.py` adds that level to every threshold of every tree in the
forest ($f - b <= t$ is $f <= t + b$). The board code stays the same and only the header changes.

= Models and results

I compared the models from lectures 14 and 15 (random forest, SVM, k-NN) with single decision
trees, all on the calibrated features. The split is by whole sessions: the last #N.test_sessions.len() sessions (#N.test_sessions.join(", "))
are the test set, the rest train. A random split of windows would put near copies of the
same moment in train and test. As a second check, leave-one-session-out uses every session as the
test set once.

#figure(
  table(columns: (auto, 1fr, 1fr, 1fr), align: (left, right, right, right),
    table.header[*Model*][*Accuracy*][*F1 (macro)*][*Leave one session out*],
    ..N.models.pairs().map(((k, v)) => (names.at(k), pct(v.accuracy), pct(v.f1), pct(v.loso))).flatten()),
  caption: [Model comparison on sessions not used for training.])

== Why a random forest

The board runs the random forest from lecture 14 (there the regressor, here the classifier): 10
decision trees, each trained on a random part of the windows and at most 3 questions deep. Each
tree votes for a class and the class with the most votes wins.

+ *It runs on the board.* The prediction runs inside the C++ firmware on the ESP32-S3 every
  0.5 s. emlearn writes the forest as a C header of plain if/else tests (70 in total) and a vote:
  no library, no stored data. k-NN would have to keep the training windows on the board and
  measure the distance to all of them each time. An SVM would need its support vectors and
  kernel maths in C.
+ *It is as accurate as the other taught models.* On the held-out sessions it scores
  #pct(board.accuracy), next to k-NN (#pct(N.models.knn.accuracy)) and the SVM
  (#pct(N.models.svm.accuracy)). On leave-one-session-out it scores #pct(board.loso), against
  #pct(N.models.knn.loso) and #pct(N.models.svm.loso). With only #N.sessions.len() sessions these
  differences are within a few windows per session, and the vote on the board narrows them.
+ *It copes with an older calibration minute.* When the demo-room sessions were calibrated with
  the empty minute of the session before, the forest lost less accuracy than a single tree or a
  deeper forest.

A single decision tree of depth 2 or 3 scores a few points lower. Deeper single trees fit the
training sessions better, but learned rules with no physical meaning, such as "f1 far above the
empty room means EMPTY". The board forest is trained on all sessions. Its C code takes the
majority of the 10 votes, so all board numbers here are computed the same way.

#figure(
  table(columns: 4, align: center,
    table.header[*true \\ predicted*][*EMPTY*][*STILL*][*MOVING*],
    ..range(3).map(i => (([EMPTY], [STILL], [MOVING]).at(i), ..N.confusion.at(i).map(str))).flatten()),
  caption: [Confusion matrix of the random forest on the test sessions. Recall: EMPTY
  #pct(N.recall.at(0)), STILL #pct(N.recall.at(1)), MOVING #pct(N.recall.at(2)).])

On these demo-room sessions EMPTY is found almost always and STILL mostly. The weakest case is
walking read as STILL: with the weak signal in that room, walking spreads the subcarriers less
than at home.

What the calibration does is easiest to see with the vote on, leaving one session out at a time.
Over all sessions, the forest without calibration finds EMPTY #pct(gain.raw.recall.at(0)) and STILL
#pct(gain.raw.recall.at(1)) of the time, with calibration EMPTY #pct(gain.calibrated.recall.at(0)) and STILL
#pct(gain.calibrated.recall.at(1)), and #pct(gain.raw.accuracy) against #pct(gain.calibrated.accuracy) overall.
In the demo room alone EMPTY goes from #pct(N.calibration_gain_demo.raw.recall.at(0)) to
#pct(N.calibration_gain_demo.calibrated.recall.at(0)). MOVING drops a little
(#pct(gain.raw.recall.at(2)) to #pct(gain.calibrated.recall.at(2))), because slow walking now has to
stand out from the empty room's own noise.

== A room the model never saw

The forest trained on all sessions was also scored on #N.unseen.len() sessions it never trained on,
three from another room and one more from the demo room (#N.unseen.map(u => u.file).join(", ")),
#N.unseen.map(u => u.windows).sum() windows in total, each calibrated on its own EMPTY block:
#pct(N.unseen_raw) correct for single predictions. A single prediction (every 0.5 s) can be wrong,
so the board shows the most common class of its last 9 predictions. This lifts the score to
#pct(N.unseen_voted). The same forest without calibration reaches #pct(N.unseen_voted_uncalibrated) on these sessions.

== Two tests at the edge of the sensing zone

- *Someone walking in the corridor, room empty.* For #N.corridor_shown.len() recordings of three minutes
  each I walked in the corridor outside the closed door. The screen showed EMPTY
  #pct(N.corridor_shown.at(0).at(0)) and #pct(N.corridor_shown.at(1).at(0)) of the time, STILL most of the
  rest. Wi-Fi goes through the wall, so moving close to the door can show as presence.
- *Someone sitting still 2 m behind the board.* Behind the board, off the path to the laptop,
  the screen showed EMPTY #pct(N.behind_shown.at(0)) of the time. A still person is only seen near
  the path between the laptop and the board.

= On the board

The board computes the four features of every window, calls the forest and shows the voted class
on the SH1106 screen together with the BOOT label, the frame count, the RSSI and the motion
feature. It joins the hotspot again by itself about 9 s after a hotspot restart. A new model
(after a calibration minute) is uploaded over the hotspot in about 20 s with `tools/ota.sh`.

The cost on the board was measured on the ESP32-S3 at 240 MHz. A test firmware ran the same
feature code (`csi_features.h`) and forest (`presence_model.h`) 2000 times on random windows and
timed them with `micros()`. RAM and flash come from the PlatformIO build of the real firmware.

#table(columns: (auto, auto), align: (left, right),
  [*What*], [*Cost*],
  [4 features from one window of 20 frames], [207 µs],
  [Random forest, one prediction], [2.8 µs],
  [CPU time at one prediction every 0.5 s], [under 0.1 %],
  [Forest code size], [1.2 kB],
  [Whole firmware, RAM], [51.7 of 327.7 kB (16 %)],
  [Whole firmware, flash], [786 kB of 3.3 MB (24 %)],
)

Almost all of the time goes to the features. The forest is a few comparisons per tree, so the board
could predict far more often. Wi-Fi delivers about 19 frames per second, so the frame rate sets the limit.

= Limits

- Few sessions (#N.sessions.len()) and one person. The model learns the path between the laptop and the board,
  so a moved board needs a new calibration minute.
- The calibration minute must be recent and the room empty during it. A baseline from an earlier
  session can make things worse, and at a demo it has to be recorded before the audience comes in.
- Movement is seen through walls and off to the side, a still person only near the path.
- A cable or metal object next to the board changes the amplitude by itself and was seen as false movement.
- STILL stays the hardest class. A stronger signal (board closer to the laptop) and more data
  would help most.
- Pre-trained models and public datasets were not used for training. A public ESP32 CSI set was
  tried as extra data and lowered the score, so it is left out.

= Reproduce

```
sh tools/hotspot.sh                      # laptop hotspot the board joins
python tools/capture_wifi.py ...         # record a session to data/presence/
python tools/presence_train.py           # compare models
python tools/presence_calibrate.py ...   # board model from an empty-room minute
sh tools/ota.sh                          # upload it over the hotspot
python tools/presence_numbers.py         # numbers and plot for this report
typst compile --root . report/report.typ   # this report
```

= AI assistance

AI assistance was used to plan the project and draft parts of the code and this report. All code and
text are reviewed and explained by the author.
