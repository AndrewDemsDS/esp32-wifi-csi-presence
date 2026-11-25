# Wi-Fi presence: recording checklist

One session = one file (`data/presence/sNN_<room>.csv`) = 3 minutes = one block of each class.
Six sessions fit in one evening. Plan for two evenings at most. Do the same steps every time.

## Why a laptop hotspot

Record and demo with the same access point: a hotspot on this laptop, 2.4 GHz, WPA2.

- The laptop goes to the demo anyway, so the board always joins the same network.
- University Wi-Fi is WPA2-Enterprise, and the board only joins WPA2 password networks.
- The model learns the path between the board and the access point. With the same laptop at
  the same distance, home and demo give the same kind of signal.

## Set up (once)

- [ ] Create the hotspot profile (pick your own password, at least 8 characters):

```
nmcli connection add type wifi ifname ap0 con-name epl428-hotspot autoconnect no \
  ssid epl428-csi 802-11-wireless.mode ap 802-11-wireless.band bg \
  ipv4.method shared ipv6.method disabled wifi-sec.key-mgmt wpa-psk \
  wifi-sec.proto rsn wifi-sec.pairwise ccmp wifi-sec.group ccmp wifi-sec.psk <password>
pkexec ufw allow in on ap0 comment epl428-hotspot
```

- [ ] Put `epl428-csi` and the password in `presence/include/secrets.h` (never commit it).
- [ ] Lock the laptop's own Wi-Fi to 2.4 GHz, because the card can run the hotspot only on the
      channel it is already using: `nmcli connection modify <wifi name> 802-11-wireless.band bg`.
- [ ] Activate the course venv once in each new terminal:
      `source ~/subject/iot_programming_epl428/.venv/bin/activate`
      (`pio` comes from the PlatformIO install, not from the venv.)

## Before each session

- [ ] Start the hotspot (again after every reboot): `sh tools/hotspot.sh`
- [ ] Laptop and board fixed about 2 to 3 m apart, both about table height. Measure and note it.
      The board can run from USB on the laptop, the cable just has to stay still.
- [ ] Check the screen: the "frames" number goes up by about 20 every second.
- [ ] Press BOOT until the "label" line shows the first block of this session's order
      (A: EMPTY, B: STILL, C: MOVING).
- [ ] Start the capture (from the repo root, course venv active):
      `python tools/capture.py /dev/ttyACM0 data/presence/s01_home.csv`
- [ ] Write the notes row (tracker below): file, date, room, distance, who.

## The session: 3 blocks of 60 s

BOOT moves the label one step: EMPTY, STILL, MOVING, then back to EMPTY. Each order below
follows that cycle, so every change is one press.

| Order | Blocks (60 s each) |
|---|---|
| A | EMPTY, STILL, MOVING |
| B | STILL, MOVING, EMPTY |
| C | MOVING, EMPTY, STILL |

Press BOOT, then change the activity right after the press, and check the screen shows the
new label. The training script drops the 1 s windows that hold two labels, and the first 8 s
and last 3 s of each block, so walking out or sitting down right after the press does no harm.

- EMPTY: nobody in the room. Leave right after the press, close the door, wait 60 s outside.
  A helper outside the room with a timer makes this easier.
- STILL: one person sitting or standing between or next to the laptop and board, not moving.
  Breathing and small hand movements are fine.
- MOVING: walk between and around the laptop and board, cross the line between them, wave arms.
- Stop the capture with Ctrl+C after the last block. It should print about 3500 rows.

Something odd happened (someone walked in, the label was wrong)? Note the time in the
notes column and carry on. Do not restart.

## Plan for the two evenings

| Session | Order | Room |
|---|---|---|
| s01, s04 | A | room 1 |
| s02, s05 | B | room 1 |
| s03, s06 | C | room 1 |
| s07 to s12 | A, B, C, A, B, C | room 2, or room 1 with the board moved |

Six sessions give 6 minutes of each class. Twelve is better. The training script keeps the
last 20 % of the session files for testing only, so the test score comes from sessions the
model has never seen.

## Training and upload

`python tools/presence_train.py` compares the models on the recorded sessions. The board model
comes from `tools/presence_calibrate.py`, which trains the random forest and moves it to the
empty-room level of the room it will run in (see "Demo day" below). Then `sh tools/ota.sh`.
The "model" line on the screen shows the class that came up most often in the last 9
predictions (4.5 s), so it takes a few seconds to follow a change.

## Upload over Wi-Fi (OTA)

Once the firmware with ArduinoOTA is on the board (one USB upload), every later upload goes
over the hotspot, with the board on its charger:

```
sh tools/ota.sh
```

The screen shows "OTA update..." and the board joins the hotspot again about 10 s later.

## Demo day: calibrate to the room

With nobody in the room, the features are not the same every day: the noise of an empty room
grows when the signal is weak (here -74 to -78 dBm) and when the Wi-Fi channel is busy. A
fixed model then reads a noisy empty room as STILL. The fix is one empty minute, about 2
minutes in total, before the audience comes in:

1. `sh tools/hotspot.sh`, laptop and board in place.
2. Leave the room (a few metres from the door, Wi-Fi goes through walls) and record 2 minutes:
   `mkdir -p data/presence/calib && python tools/capture_wifi.py data/presence/calib/demo.csv`
   (Ctrl+C after 120 s).
3. `python tools/presence_calibrate.py data/presence/calib/demo.csv`. It warns when someone
   moved during the minute: record again then.
4. `sh tools/ota.sh`.

## Pre-demo checklist

- [ ] "frames" goes up by about 20 every second.
- [ ] BOOT still changes the label.
- [ ] Empty room shows "model EMPTY", sitting still "model STILL", walking "model MOVING".
      Try each for 10 s before the audience arrives.
- [ ] Laptop on its charger, nobody else connected to the hotspot.
- [ ] Keep the laptop's own network quiet during the calibration minute and the demo: close
      sync clients, browser tabs that stream, and other network tools. The hotspot shares the
      laptop's Wi-Fi radio, and its own traffic makes an empty room look like STILL (measured at
      home on 2026-11-25: EMPTY 79 % with the radio quiet, 9 % with it busy). If the hotspot keeps
      running with the laptop's Wi-Fi disconnected, that is the cleanest setup.
- [ ] Record 2 minutes for the calibration, not 1: the median then ignores up to a minute of
      someone moving nearby.

If "frames" stops or grows slowly:

1. Move the board closer to the laptop (1 to 2 m).
2. Check the hotspot runs: `sh tools/hotspot.sh` prints the channel. The board joins again
   by itself within about 10 s.
3. Stuck on "Connecting to WiFi": check the name and password in `secrets.h`, then upload again.

## Tracker

Distance = laptop to board in metres. Who = the people in the room during STILL and MOVING.

| File | Date | Room | Blocks | Distance | Who | Notes |
|---|---|---|---|---|---|---|
| s01_home to s06_home | 2026-11-18 | home | A, A, C, B, A, C | 2 to 3 | 1 | first real sessions |
| s07_demo | 2026-11-19 | demo | B | 2 to 3 | 1 | first demo-room session |
| s08_demo to s13_demo | 2026-11-25 | demo | A, B, C, A, B, C | 2 to 3 | 1 | board on a charger, hotspot on channel 1, s08 has a noisy EMPTY block |
| test/s14_room2 to s16_room2 | 2026-11-20 | room 2 | A, C, B | 2 to 3 | 1 | a room the model never trained on |
| test/s17_demo | 2026-11-25 | demo | A | 2 to 3 | 1 | unseen test of the retrained model |
| test/s18_still_behind | 2026-11-25 | demo | STILL only, 60 s | 2 to 3 | 1 | sitting still about 2 m behind the board, outside the laptop-board path: read as EMPTY 92 % (the label column is not used) |
| empty/e01 to e03 | 2026-11-25 | demo | EMPTY only | 2 to 3 | 0 | room empty, one person walking in the corridor the whole time |
