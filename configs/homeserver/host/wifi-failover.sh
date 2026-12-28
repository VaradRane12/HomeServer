#!/bin/bash
# Backup internet for both servers: ethernet first, home Wi-Fi second, "phone-hotspot" hotspot last.
# Run on homeserver:  bash ~/wifi-failover.sh   (asks for homeserver2's sudo password, then homeserver's)
set -uo pipefail
HOT="phone-hotspot"
H2=(-o HostKeyAlias=192.168.0.102 -i "$HOME/.ssh/a1key" homeserver2@HS2_TAILSCALE_IP)

echo ">> homeserver2: home Wi-Fi above the hotspot (enter homeserver2's password)"
scp -q -o HostKeyAlias=192.168.0.102 -i "$HOME/.ssh/a1key" "$HOME/wifi-failover-hs2.sh" homeserver2@HS2_TAILSCALE_IP:/tmp/wifi-failover-hs2.sh
ssh -t "${H2[@]}" "sudo bash /tmp/wifi-failover-hs2.sh; rm -f /tmp/wifi-failover-hs2.sh"
INFO=$(ssh "${H2[@]}" 'cat ~/.hotspot; rm -f ~/.hotspot')
SSID=$(sed -n 's/^SSID=//p' <<<"$INFO"); KEYMGMT=$(sed -n 's/^KEYMGMT=//p' <<<"$INFO"); PSK=$(sed -n 's/^PSK=//p' <<<"$INFO")
[ -n "$SSID" ] && [ -n "$PSK" ] || { echo "!! couldn't read the hotspot settings from homeserver2"; exit 1; }

echo ">> homeserver: add the hotspot as last-resort Wi-Fi (enter homeserver's password)"
sudo nmcli con delete "$HOT" >/dev/null 2>&1
sudo nmcli con add type wifi ifname wlp3s0 con-name "$HOT" ssid "$SSID" \
  wifi-sec.key-mgmt "${KEYMGMT:-wpa-psk}" wifi-sec.psk "$PSK" \
  connection.autoconnect yes connection.autoconnect-priority -10 >/dev/null && echo "   added"
sudo nmcli con mod "HOME_WIFI" connection.autoconnect-priority 10   # home 2.4 GHz (home)
echo ">> done"
nmcli -t -f NAME,AUTOCONNECT-PRIORITY con show | grep -E "$HOT|HOME_WIFI"
