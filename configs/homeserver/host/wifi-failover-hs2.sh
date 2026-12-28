#!/bin/bash
# runs on homeserver2 with sudo (copied there by wifi-failover.sh)
HOT="phone-hotspot"
nmcli con mod HOME_WIFI connection.autoconnect-priority 10 && echo "   HOME_WIFI priority 10"
nmcli con mod "$HOT" connection.autoconnect-priority -10 && echo "   $HOT priority -10"
{ echo "SSID=$(nmcli -g 802-11-wireless.ssid con show "$HOT")"
  echo "KEYMGMT=$(nmcli -g 802-11-wireless-security.key-mgmt con show "$HOT")"
  echo "PSK=$(nmcli -s -g 802-11-wireless-security.psk con show "$HOT")"; } > /home/homeserver2/.hotspot
chown homeserver2: /home/homeserver2/.hotspot; chmod 600 /home/homeserver2/.hotspot
nmcli con up HOME_WIFI >/dev/null 2>&1 && echo "   wifi: back on HOME_WIFI" || echo "   wifi: HOME_WIFI not in range, staying on hotspot"
