// Numbers come from results/numbers.json (tools/presence_numbers.py). Build: typst compile --root . report/report.typ
#let N = json("../results/numbers.json")
#let pct(x) = str(calc.round(x * 100)) + " %"
#let board = N.models.at(N.board_model)
#let names = ("tree_d2": "Decision tree, depth 2", "tree_d3": "Decision tree, depth 3",
  "tree_d5": "Decision tree, depth 5", "forest": "Random forest, 10 trees of depth 3 (on the board)",
  "svm": "SVM (SVC)", "knn": "k-NN, k = 3")
#let home = N.sessions.filter(s => s.contains("home")).len()
#let s17 = N.unseen.find(u => u.file.starts-with("s17"))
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
the models had not seen, and ran the random forest live on the board: it is trained on the
laptop and runs entirely on the board, as in the course's machine learning lab [6]. Code and data
are in the GitHub repository.

= Data collection

The board joins a Wi-Fi hotspot on the laptop (2.4 GHz, WPA2) and sends 20 pings a second to it.
Each reply gives one CSI frame: the amplitude of 64 subcarriers (sub-frequencies of the channel)
and the RSSI (signal strength). The CSI and ping functions come from the ESP-IDF documentation [7],
since the Arduino Wi-Fi class used in the KIOS lab [5] has no CSI. The firmware is C++ on the
Arduino core with PlatformIO, built on the board code of Lab 5 [3]. CSI is not available from stock MicroPython. The laptop and board are 2 to 3 m apart. A new
model reaches the board over the hotspot with ArduinoOTA, so the board can stay on its charger.

The person presses the BOOT button (with a `millis()` lockout as in Lab 3 [4]) to change the label
(EMPTY, STILL, MOVING) shown on the screen,
and the label is saved with every frame. A session is about three minutes with one block of each
class. The training set has #N.sessions.len() sessions (#home at home, #(N.sessions.len() - home) in the demo room),
#N.frames frames at about 19 per second (#N.minutes minutes). Each row of the CSV file is
`t_ms, rssi, label, a0 ... a63`, where `t_ms` is the board's timestamp in milliseconds.

#figure(image("../results/session_plot.png", width: 100%),
  caption: [Mean amplitude of each frame in one session. Walking spreads the amplitude, an empty room
  stays steady, sitting shows a slow drift.])

= Features and labelling

The frames are cut into windows of 20 frames (about 1 s), a new window every 10 frames. Each window
gives four features, simple statistics of the window as in the ESP32-S3 motion classification
case study of lecture 15 [2], the same ones on the PC (Python) and on the board (C): f0 the spread of the
mean amplitude, f1 the mean spread of each subcarrier, f2 the spread of the RSSI, f3 the mean
absolute change of the mean amplitude from one frame to the next. A live run on the board matched the
Python values within 1e-6. Windows that mix two labels are dropped. I also drop the first 8 s and
the last 3 s of each block, because the person is still walking out or sitting down there.
This leaves #N.windows_used windows: #N.windows_per_class.at(0) EMPTY, #N.windows_per_class.at(1) STILL and
#N.windows_per_class.at(2) MOVING.

== Why an empty room is hard

With nobody in the room, the features are not the same in every session. The subcarrier spread f1
of an empty room ranged from #num(calc.min(..N.empty_f1)) to #num(calc.max(..N.empty_f1)), and it follows the signal
strength: across the #N.empty_f1.len() labelled sessions the correlation between the RSSI and the
empty-room f1 is #num(N.rssi_corr). A weak signal is noisier. In the demo room the board receives the
laptop at about #str(calc.round(N.rssi_demo_today)) dBm, the weakest of all sessions, so an empty room there
can look like someone sitting still. A calibration step that shifts every threshold by a fresh
empty-room minute was tried. Scored without using the test labels (calibrated on the first 30 s of
each held-out session's empty block, which were then not scored), it lifted EMPTY in that room but
lowered MOVING and the overall score, and it needs an empty room right before use. The final model
does not use it.

= Models and results

I compared the models from lectures 14 and 15 [1, 2] (random forest, SVM, k-NN) with single decision
trees [9]. The split is by whole sessions: the last #N.test_sessions.len() sessions (#N.test_sessions.join(", "))
are the test set, the rest train. A random split of windows would put near copies of the
same moment in train and test. As a second check, leave-one-session-out uses every session as the
test set once.

#figure(
  table(columns: (auto, 1fr, 1fr, 1fr), align: (left, right, right, right),
    table.header[*Model*][*Accuracy*][*F1 (macro)*][*Leave one session out*],
    ..N.models.pairs().map(((k, v)) => (names.at(k), pct(v.accuracy), pct(v.f1), pct(v.loso))).flatten()),
  caption: [Model comparison on sessions not used for training.])

== Why a random forest

The board runs the random forest from lecture 14 [1] (there the regressor, here the classifier)
[10]: 10 decision trees, each trained on a random part of the windows and at most 3 questions
deep. Each tree votes for a class and the class with the most votes wins.

+ *It is small and fixed on the board.* emlearn [8] writes the forest as a C header of plain
  if/else tests and a vote, about 1.2 kB of code that runs in 2.8 µs. Its size does not grow with
  the data. k-NN would carry all #N.windows_used training windows (about 60 kB) and compare each new
  window with every one of them; an SVM would carry its support vectors and kernel maths in C.
+ *It is not the most accurate model here.* On the held-out sessions the SVM scores
  #pct(N.models.svm.accuracy) and k-NN #pct(N.models.knn.accuracy) against the forest's #pct(board.accuracy); leaving one
  session out, #pct(N.models.svm.loso), #pct(N.models.knn.loso) and #pct(board.loso). A single tree of depth 5 is close too
  (#pct(N.models.tree_d5.loso)), and emlearn could export it as well. There is no accuracy reason
  for the forest: I kept it because it is the model taught in lecture 14 and it fits the board with
  room to spare. With #N.sessions.len() sessions these gaps are a few windows per session.

The board forest is trained on all sessions. Its C code takes the majority of the 10 votes (hard
voting) while scikit-learn averages probabilities, so all board numbers here are computed the board's way.

#figure(
  table(columns: 4, align: center,
    table.header[*true \\ predicted*][*EMPTY*][*STILL*][*MOVING*],
    ..range(3).map(i => (([EMPTY], [STILL], [MOVING]).at(i), ..N.confusion.at(i).map(str))).flatten()),
  caption: [Confusion matrix of the random forest on the test sessions. Recall: EMPTY
  #pct(N.recall.at(0)), STILL #pct(N.recall.at(1)), MOVING #pct(N.recall.at(2)).])

The test sessions were recorded in the demo room on the same day as four of the training
sessions. The usual mistake is an empty room read as STILL (the weak signal described above);
walking read as STILL comes second. A single prediction (every 0.5 s) can be wrong, so the board
shows the most common class of its last 9 predictions. On the screen the same three sessions are
right #pct(N.heldout_voted) of the time. Leaving one session out, the screen is right
#pct(N.loso_shown.accuracy) of the time (EMPTY #pct(N.loso_shown.recall.at(0)), STILL #pct(N.loso_shown.recall.at(1)),
MOVING #pct(N.loso_shown.recall.at(2))), and over the demo-room sessions alone #pct(N.loso_shown_demo.accuracy). All these
scores leave out the first 8 s and the last 3 s of each block, where the person is still
sitting down or walking out, so on the screen a change also takes a few seconds longer than these
numbers suggest.

== Sessions the model never saw

The forest trained on all sessions was also scored on sessions kept out of training. In a room it
never trained on (#N.unseen.filter(u => u.file.contains("room2")).map(u => u.file).join(", ")), the screen is right #pct(N.room2_voted) of
the time. One more session in the demo room (#s17.file, #s17.windows windows) scores #pct(s17.voted) on the screen,
mostly because its empty room reads as STILL.

== Two tests at the edge of the sensing zone

- *Someone walking in the corridor, room empty.* For #N.corridor_shown.len() recordings of three minutes
  each I walked in the corridor outside the closed door. The screen showed EMPTY
  #N.corridor_shown.map(c => pct(c.at(0))).join(", ") of the time, STILL most of the rest. Wi-Fi goes through the wall, so moving close to the door can show as presence.
- *Someone sitting still 2 m behind the board.* Behind the board, off the path to the laptop,
  the screen showed EMPTY #pct(N.behind_shown.at(0)) of the time. A still person is only seen near
  the path between the laptop and the board.

= On the board

The board computes the four features of every window, calls the forest and shows the voted class
on the SH1106 screen together with the BOOT label, the frame count, the RSSI and the motion
feature. It joins the hotspot again by itself about 9 s after a hotspot restart, as in the KIOS
lab's reconnect loop [5]. A new model is uploaded over the hotspot in about 20 s with `tools/ota.sh`.

The cost on the board was measured on the ESP32-S3 at 240 MHz. A test firmware ran the same
feature code (`csi_features.h`) and forest (`presence_model.h`) 2000 times on random windows and
timed them with `micros()`, as the machine learning lab [6] measures inference latency. RAM and
flash come from the PlatformIO build of the real firmware.

#table(columns: (auto, auto), align: (left, right),
  [*What*], [*Cost*],
  [4 features from one window of 20 frames], [207 µs],
  [Random forest, one prediction], [2.8 µs],
  [Model CPU time at one prediction every 0.5 s], [under 0.1 %],
  [Forest code size], [1.2 kB],
  [Whole firmware, RAM], [51.7 of 327.7 kB (16 %)],
  [Whole firmware, flash], [786 kB of 3.3 MB (24 %)],
)

Almost all of the time goes to the features. The forest is a few comparisons per tree, so the board
could predict far more often. Wi-Fi delivers about 19 frames per second, so the frame rate sets the limit.

= Limits

- Few sessions (#N.sessions.len()) and one person. The model learns the path between the laptop and the board,
  so a moved board or a new room can need new recordings.
- An empty room with a weak signal or a busy channel can read as STILL. The laptop's own traffic
  on the hotspot makes this worse, so it should stay quiet during use.
- Movement is seen through walls and off to the side, a still person only near the path.
- A cable or metal object next to the board changes the amplitude by itself and was seen as false movement.
- EMPTY in a weak-signal room is the hardest case. A stronger signal (board closer to the laptop)
  and more data would help most.
- Pre-trained models and public datasets were not used for training. A public ESP32 CSI set was
  tried as extra data and lowered the score, so it is left out.

= Reproduce

```
sh tools/hotspot.sh                      # laptop hotspot the board joins
python tools/capture_wifi.py ...         # record a session to data/presence/
python tools/presence_train.py           # compare models, write the board model
sh tools/ota.sh                          # upload it over the hotspot
python tools/presence_numbers.py         # numbers and plot for this report
typst compile --root . report/report.typ   # this report
```

= References

Course material (EPL428 IoT Programming, University of Cyprus, fall 2026):

+ Lecture 14, "Nonlinear time series analysis", slide 78: random forest (`RandomForestRegressor`).
+ Lecture 15, "Time series classification and clustering": accuracy and train/test split (slide 7),
  F1 score (slide 8), `KNeighborsClassifier` (slide 53), ESP32-S3 motion classification with
  window statistics as features (slides 97 to 100).
+ Lab 5 project, `LabSupport.cpp`: board start-up and OLED screen.
+ Lab 3: `millis()` lockout for a button (shake counter).
+ KIOS IoT lab: Wi-Fi connection and reconnection (`initWiFi`, `maintainWiFi`).
+ Lab "Machine learning on the LilyGo T-Beam S3 Supreme": training on a computer, inference on the
  board, measuring inference latency.

Other sources:

#set enum(start: 7)
+ Espressif Systems, ESP-IDF Programming Guide v4.4 (ESP32-S3), "Wi-Fi Channel State Information" and
  "ICMP Echo". https://docs.espressif.com/projects/esp-idf/en/v4.4/esp32s3/
+ J. Nordby et al., "emlearn: Machine Learning inference engine for Microcontrollers and Embedded
  Devices", Zenodo, 2019. https://doi.org/10.5281/zenodo.2589394
+ F. Pedregosa et al., "Scikit-learn: Machine Learning in Python", _JMLR_ 12, 2825--2830, 2011.
+ L. Breiman, "Random Forests", _Machine Learning_ 45(1), 5--32, 2001. https://doi.org/10.1023/A:1010933404324

= AI assistance

AI assistance was used to plan the project and draft parts of the code and this report. All code and
text are reviewed and explained by the author.
