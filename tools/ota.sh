#!/bin/sh
# Upload the firmware to the board over the laptop hotspot (no USB cable).
# Run from the project folder:  sh tools/ota.sh
# The board is the station on the hotspot (ap0). Its address comes from the neighbour table.
# The OTA password is the hotspot password from secrets.h.
MAC=$(iw dev ap0 station dump | awk '/^Station/ {print $2; exit}')
BOARD_IP=$(ip neigh show dev ap0 | awk -v m="$MAC" '$3 == m {print $1; exit}')
[ -n "$BOARD_IP" ] || { echo "Board not found on the hotspot (ap0). Is it on and connected?"; exit 1; }
OTA_PASSWORD=$(sed -n 's/^#define WIFI_PASSWORD "\(.*\)"/\1/p' presence/include/secrets.h)
export BOARD_IP OTA_PASSWORD
echo "Uploading to $BOARD_IP"
cd presence && pio run -e ota -t upload
