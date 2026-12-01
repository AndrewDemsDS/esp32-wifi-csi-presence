# Wi-Fi CSI presence sensing on an ESP32-S3

An ESP32-S3 board tells whether a room is EMPTY, someone is sitting STILL, or someone is MOVING.
It uses no camera and nothing worn on the body, only the Wi-Fi signal between the board and a
laptop hotspot. The classifier is a small random forest that runs on the board itself.

The repository holds the firmware, the PC tools, the recorded dataset (21 labelled recordings,
about an hour of CSI) and a short report.

![Mean CSI amplitude of one session: steady when the room is empty, a slow drift when someone sits, a wide spread when someone walks](results/session_plot.png)

## How it works

1. The board (LilyGO T-Beam Supreme) joins a 2.4 GHz hotspot and pings it 20 times a second.
2. Each reply gives one frame of channel state information (CSI): the amplitude of 64
   subcarriers. A person near the path between the laptop and the board changes those amplitudes.
3. Every second of frames becomes four features (how much the mean amplitude, the subcarriers
   and the RSSI vary).
4. A random forest of 10 trees, depth 3, turns the features into a class.
   [emlearn](https://github.com/emlearn/emlearn) writes it as a C header of plain if/else tests.
5. The screen shows the most common class of the last 9 predictions (4.5 s).

An empty room does not look the same every day: a weak signal or a busy channel makes it noisier,
and then the board can read it as STILL. That is the main limit (see the report).

## Results

13 training sessions (6 at home, 7 in a demo room), 41 minutes, 3715 labelled windows of one
second. Every score is on whole sessions the model did not train on.

| Random forest on the board | Accuracy |
|---|---|
| Held-out sessions (s11 to s13), single predictions | 0.81 |
| The same, on the screen (vote over 9 predictions) | 0.91 |
| Leave one session out, on the screen | 0.80 |
| A room it never trained on (3 sessions), on the screen | 0.81 |

On the held-out sessions the recall is 0.71 for EMPTY, 0.94 for STILL and 0.82 for MOVING. The
usual mistake is an empty room read as STILL when the signal is weak. A person sitting still is only
seen near the path between the laptop and the board, and movement is seen through a wall.
The comparison with decision trees, an SVM and k-NN, and the limits, are in
[report/report.pdf](report/report.pdf).

## Dataset

`data/presence/` holds the recordings as CSV, one CSI frame per line:
`t_ms, rssi, label, a0 ... a63`. [data/README.md](data/README.md) describes the format, the
classes and every file.

| Folder | Content |
|---|---|
| `data/presence/` | 13 training sessions, three minutes each, one block of each class |
| `data/presence/test/` | 5 sessions kept out of training, 3 of them in another room |
| `data/presence/empty/` | 3 empty-room recordings with someone walking in the corridor |
| `data/presence/sample/` | 5 synthetic files, so the tools and tests run without a board |

## Layout

```
presence/     firmware (C++, Arduino, PlatformIO)
tools/        PC side: capture, features, training, plots
data/         the recorded sessions
results/      the numbers and the plot the report quotes
report/       the report (PDF) and its Typst source
```

## Run the tools

Python 3.12 with the packages in `requirements.txt`. Run everything from the repository root.

```
pip install -r requirements.txt
python tools/presence_train.py      # compare the models on the recorded sessions
python tools/presence_numbers.py    # write results/numbers.json and the plot
python tools/presence_make_fake.py  # synthetic sessions for the checks
python tools/test_presence.py       # checks, plain asserts
```

## Run it on a board

You need a LilyGO T-Beam Supreme (ESP32-S3) and [PlatformIO](https://platformio.org). The
hotspot scripts are for Linux with NetworkManager. Any 2.4 GHz WPA2 access point works for
recording.

1. Start a 2.4 GHz WPA2 hotspot (`sh tools/hotspot.sh`) and put its name and password in
   `presence/include/secrets.h` (copy `secrets.h.example`).
2. Build and upload from `presence/` with `pio run -t upload`. The first upload goes over USB,
   after that `sh tools/ota.sh` uploads over the hotspot.
3. Keep the board 2 to 3 m from the hotspot. The screen shows the prediction.
   `python tools/presence_train.py` retrains the model after new recordings, then `sh tools/ota.sh`.

To record your own sessions, follow [presence/RECORDING.md](presence/RECORDING.md).

## Background

This started as the course project for EPL428 IoT Programming (University of Cyprus, fall 2026).
The code reuses what the course taught: board start-up and the screen come from the Lab 5
support code, and the Wi-Fi connect code from the KIOS IoT lab. Anything not taught is marked
`NEW` in the code, with where it comes from and why it is used.

## License

MIT, see [LICENSE](LICENSE). It covers my own code, the recorded sessions and the report. The
board start-up and screen code in `presence/src/board.cpp` and the Wi-Fi connect code come from
the course labs and stay with their authors. `presence/include/presence_model.h` is written by
[emlearn](https://github.com/emlearn/emlearn), which is also MIT.

## AI assistance

AI assistance was used to plan the project and draft parts of the code. All code is reviewed and
explained by the author.
