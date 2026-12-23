#!/bin/bash
# A card that is put in stays in state 'detected' until someone provisions it,
# and ModemManager reports "sim-missing" until then. Do what the bring-up does
# at boot whenever the modem reports a change in the slots.
set -u
D=/usr/libexec/munch-modem
DEV=qrtr://3
export MODEM_LOG=/var/log/munch-modem.log

cards() { timeout 8 qmicli -d $DEV --uim-get-card-status 2>/dev/null; }

check() {
	local c present apps slot
	for _ in $(seq 1 10); do
		c=$(cards)
		present=$(grep -c "Card state: 'present'" <<< "$c")
		apps=$(grep -c "Application type: *'usim" <<< "$c")
		[ "$apps" -ge "$present" ] && break
		sleep 1
	done

	grep -q "Application state: 'detected'" <<< "$c" || return

	# Go on using the card that was selected last. The modem has forgotten it
	# by now, and ModemManager may have too, so look in its log.
	slot=$(journalctl -b -u ModemManager.service -o cat --no-pager |
		sed -n 's/.*SIM slot \([12]\) is now primary$/\1/p' | tail -n 1)
	[ -n "$slot" ] && echo "$slot" > /var/lib/munch-modem/primary-slot

	echo "$present card(s) present, not all set up"
	# Asking the modem to register while it does so by itself can get it stuck,
	# so keep ModemManager away until that is done.
	systemctl stop ModemManager.service
	$D/sim-provision
	for _ in $(seq 1 20); do
		timeout 5 qmicli -d $DEV --nas-get-serving-system 2>/dev/null |
			grep -q "Registration state: 'registered'" && break
		sleep 0.5
	done
	systemctl start ModemManager.service
}

check
while IFS= read -r _; do
	# one event is several lines, and a tray with two cards several events
	while IFS= read -r -t 1 _; do :; done
	check
done < <(exec qmicli -d $DEV --uim-monitor-slot-status)
echo "lost the modem"
exit 1
