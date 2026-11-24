#!/bin/sh
# Start the laptop hotspot that the board joins (NetworkManager profile "epl428-hotspot").
# Run it after every reboot, before recording and before the demo:  sh tools/hotspot.sh
#
# The laptop's Wi-Fi card can run a hotspot next to its normal Wi-Fi connection only on the
# same channel. The board needs 2.4 GHz, so the normal connection must be on 2.4 GHz too.
CH=$(iw dev wlan0 info | awk '/channel/ {print $2}')
if [ -z "$CH" ] || [ "$CH" -gt 14 ]; then
  echo "The laptop Wi-Fi is not on a 2.4 GHz channel (channel: ${CH:-none}). Lock it with:"
  echo "  nmcli connection modify <wifi name> 802-11-wireless.band bg"
  echo "then reconnect and run this again."
  exit 1
fi
# The hotspot gets its own virtual interface ap0, which is gone after a reboot.
ip link show ap0 >/dev/null 2>&1 || pkexec iw dev wlan0 interface add ap0 type __ap addr 02:c7:a1:3e:bc:b4
nmcli connection modify epl428-hotspot 802-11-wireless.channel "$CH"
nmcli connection up epl428-hotspot
echo "Hotspot epl428-csi on channel $CH"
