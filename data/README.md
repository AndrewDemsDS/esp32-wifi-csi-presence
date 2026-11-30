# Dataset: Wi-Fi CSI presence recordings (ESP32-S3)

21 recordings of Wi-Fi channel state information (CSI), about 62 minutes and 71 000 frames,
labelled EMPTY, STILL or MOVING. One person, three rooms, recorded 2026-11-18 to 2026-11-25.

## Setup

- Receiver: LilyGO T-Beam Supreme (ESP32-S3), firmware in `presence/`.
- Transmitter: a laptop Wi-Fi hotspot, 2.4 GHz, 20 MHz channel, WPA2.
- The board pings the hotspot 20 times a second. Each reply gives one CSI frame.
- Laptop and board 2 to 3 m apart, both at about table height.
- Labels come from the BOOT button on the board, pressed by the person at each change.

## File format

CSV, no header row, one frame per line, 67 integer columns:

| Column | Meaning |
|---|---|
| `t_ms` | milliseconds since the board started |
| `rssi` | signal strength of the frame in dBm |
| `label` | 0 EMPTY, 1 STILL, 2 MOVING |
| `a0` to `a63` | amplitude of each of the 64 subcarriers (small integers, mostly under 40) |

`a0` and `a27` to `a37` are always 0: the chip reports no CSI for the DC and guard subcarriers.
The amplitude is `sqrt(real² + imag²)` of the raw CSI, rounded down. Phase is not stored.

Lines that start with `#` are comments from the board. Some files may hold the header line
`t_ms,rssi,label,a0,...`. `load_session()` in `tools/presence_features.py` handles both:

```python
import sys; sys.path.insert(0, "tools")
import presence_features as pf
frames = pf.load_session("data/presence/s01_home.csv")   # pandas DataFrame, 67 columns
windows = pf.session_windows(frames)                      # 1 s windows, 4 features, label
```

## Classes

- EMPTY: nobody in the room, door closed.
- STILL: one person sitting or standing near the line between the laptop and the board.
- MOVING: one person walking between and around the laptop and the board.

A session is about three minutes with one 60 s block of each class. The frames around a
button press are mislabelled by a second or two, so the training script drops the first 8 s
and the last 3 s of each block.

## Recordings

Frames per class are EMPTY / STILL / MOVING. RSSI is the mean over the file.

### Training sessions (`data/presence/`)

| File | Room | Frames | Seconds | RSSI | Frames per class |
|---|---|---|---|---|---|
| s01_home.csv | home | 3699 | 185 | -73 | 1092 / 1124 / 1483 |
| s02_home.csv | home | 3703 | 185 | -75 | 1378 / 1338 / 987 |
| s03_home.csv | home | 3697 | 185 | -74 | 1258 / 938 / 1501 |
| s04_home.csv | home | 3697 | 185 | -75 | 1269 / 1259 / 1169 |
| s05_home.csv | home | 3702 | 185 | -72 | 1315 / 1129 / 1258 |
| s06_home.csv | home | 3702 | 185 | -72 | 1293 / 1182 / 1227 |
| s07_demo.csv | demo room | 3502 | 190 | -66 | 1107 / 1218 / 1177 |
| s08_demo.csv | demo room | 3464 | 185 | -76 | 1295 / 1020 / 1149 |
| s09_demo.csv | demo room | 3520 | 185 | -75 | 1202 / 1067 / 1251 |
| s10_demo.csv | demo room | 3533 | 185 | -74 | 1501 / 796 / 1236 |
| s11_demo.csv | demo room | 3547 | 185 | -75 | 1302 / 1048 / 1197 |
| s12_demo.csv | demo room | 3550 | 185 | -74 | 1195 / 1124 / 1231 |
| s13_demo.csv | demo room | 3471 | 185 | -75 | 1321 / 910 / 1240 |

The report trains on s01 to s10 and tests on s11 to s13. s08 has a noisy EMPTY block.

### Unseen test sessions (`data/presence/test/`)

Never used for training.

| File | Room | Frames | Seconds | RSSI | Notes |
|---|---|---|---|---|---|
| s14_room2.csv | room 2 | 3803 | 190 | -64 | a room with no training session |
| s15_room2.csv | room 2 | 3802 | 190 | -65 | |
| s16_room2.csv | room 2 | 3806 | 190 | -66 | |
| s17_demo.csv | demo room | 3551 | 185 | -77 | |
| s18_still_behind.csv | demo room | 1140 | 60 | -74 | see below |

`s18_still_behind.csv` is one person sitting still about 2 m behind the board, off the path to
the laptop, for 60 s. Its label column is 0 in every row and is not the truth: the file
tests what the board shows for a still person outside the sensing zone.

### Empty room with corridor traffic (`data/presence/empty/`)

| File | Room | Frames | Seconds | RSSI |
|---|---|---|---|---|
| e01.csv | demo room | 3519 | 185 | -74 |
| e02.csv | demo room | 3533 | 185 | -73 |
| e03.csv | demo room | 3526 | 185 | -74 |

The room is empty and the door closed, with one person walking in the corridor outside the
whole time. All rows are labelled EMPTY. `e03.csv` is the calibration file of the model in
`presence/include/presence_model.h`.

### Synthetic sample (`data/presence/sample/`)

`fake_01.csv` to `fake_05.csv` are made by `tools/presence_make_fake.py` and are not
measurements. They exist so the tools and tests run without a board. Do not train on them.

## Limits

- One person and three rooms. A model trained here learns this laptop, this board and these
  paths.
- The empty-room noise level changes with the signal strength and the channel traffic, from
  session to session. Shift each session by its own EMPTY level before comparing them
  (`calibrate()` in `tools/presence_features.py`).
- The demo room shares its Wi-Fi channel with a campus network, so those sessions hold more
  outside traffic than the home ones.
- Amplitude only, at about 19 to 20 frames a second. The rate drops a little when the signal
  is weak.

## License

MIT, see [LICENSE](../LICENSE). If you use the data, cite the repository
([CITATION.cff](../CITATION.cff)).
