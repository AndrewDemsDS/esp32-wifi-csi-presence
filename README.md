# Wi-Fi presence sensing on an ESP32-S3

Course project for EPL428 IoT Programming (University of Cyprus, fall 2026).

A LilyGO T-Beam Supreme (ESP32-S3) tells whether a room is EMPTY, someone is sitting STILL, or
someone is MOVING. It uses no camera and nothing worn on the body. The board pings a Wi-Fi hotspot
20 times a second and reads the channel state information (CSI) of each reply: the amplitude of
64 subcarriers. A person in the room changes those amplitudes. A small random forest (10 trees)
on the board turns them into one of the three classes and shows it on the screen.

## Results

Seven recorded sessions (6 at home, 1 in the demo room), 2056 labelled windows of one second.
Scores are on whole sessions the model did not train on.

| | Accuracy |
|---|---|
| Held-out sessions | 0.83 |
| Leave one session out | 0.82 |
| Unseen room, with the vote over 9 predictions | 0.80 |

STILL is the weakest class. The full write-up is in `report/report.pdf`.

## Layout

```
presence/     firmware (C++, Arduino, PlatformIO)
tools/        PC side: capture, features, training, plots
data/         recorded sessions (CSV: t_ms, rssi, label, a0 ... a63)
results/      the numbers and the plot the report quotes
report/       the report and its source
```

## Run it

1. Start a 2.4 GHz WPA2 hotspot (`sh tools/hotspot.sh` on Linux) and put its name and password
   in `presence/include/secrets.h` (copy `secrets.h.example`).
2. Build and upload from `presence/` with `pio run -t upload` (the first time over USB, after
   that `sh tools/ota.sh` uploads over the hotspot).
3. Keep the board 2 to 3 m from the hotspot. With nobody in the room, record one minute and run
   `python tools/presence_calibrate.py` on it, then `sh tools/ota.sh`. The screen shows the prediction.

To record your own data, follow [presence/RECORDING.md](presence/RECORDING.md).
`python tools/presence_train.py` compares the models.

## Code from the course

The code reuses what the course taught. Board start-up and the screen come from the Lab 5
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
