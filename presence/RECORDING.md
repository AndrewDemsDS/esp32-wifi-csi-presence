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

At the top of `tools/presence_train.py` set `DATA_FOLDER = "data/presence"` (the real
recordings, not the fake ones in `sample/`) and `EXPORT = True`. Then:

```
python tools/presence_train.py
cd presence && pio run -t upload
```

The script prints the model comparison and writes `presence/include/presence_model.h`. After
the upload the "model" line on the screen shows the live prediction: the class that came up
most often in the last 9 predictions (4.5 s), so it takes a few seconds to follow a change.

## Demo day: calibration in the demo room

The new room changes the signal, so add a short session from that room and retrain. About
15 minutes in total.

1. `sh tools/hotspot.sh`, then place laptop and board 2 to 3 m apart, as at home.
2. Record 2 to 3 minutes of each class (order A, longer blocks):
   `python tools/capture.py /dev/ttyACM0 data/presence/s13_demo.csv`
3. Train and upload as above.

## Pre-demo checklist

- [ ] "frames" goes up by about 20 every second.
- [ ] BOOT still changes the label.
- [ ] Empty room shows "model EMPTY", sitting still "model STILL", walking "model MOVING".
      Try each for 10 s before the audience arrives.
- [ ] Laptop on its charger, nobody else connected to the hotspot.

If "frames" stops or grows slowly:

1. Move the board closer to the laptop (1 to 2 m).
2. Check the hotspot runs: `sh tools/hotspot.sh` prints the channel. The board joins again
   by itself within about 10 s.
3. Stuck on "Connecting to WiFi": check the name and password in `secrets.h`, then upload again.

## Tracker

Distance = laptop to board in metres. Who = the people in the room during STILL and MOVING.

| File | Date | Room | Order | Distance | Who | Notes |
|---|---|---|---|---|---|---|
| s01_ |  |  | A |  |  |  |
| s02_ |  |  | B |  |  |  |
| s03_ |  |  | C |  |  |  |
| s04_ |  |  | A |  |  |  |
| s05_ |  |  | B |  |  |  |
| s06_ |  |  | C |  |  |  |
| s07_ |  |  | A |  |  |  |
| s08_ |  |  | B |  |  |  |
| s09_ |  |  | C |  |  |  |
| s10_ |  |  | A |  |  |  |
| s11_ |  |  | B |  |  |  |
| s12_ |  |  | C |  |  |  |
| s13_demo |  |  | A |  |  | calibration |
