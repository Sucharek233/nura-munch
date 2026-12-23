#!/bin/bash
# A card that is put in stays in state 'detected' until someone provisions it,
# and ModemManager reports "sim-missing" until then. Do what the bring-up does
# at boot whenever the modem reports a change in the slots.
set -u
D=/usr/libexec/munch-modem
DEV=qrtr://3
export MODEM_LOG=/var/log/munch-modem.log
two=

cards() { timeout 8 qmicli -d $DEV --uim-get-card-status 2>/dev/null; }

check() {
	local c present apps
	for _ in $(seq 1 10); do
		c=$(cards)
		present=$(grep -c "Card state: 'present'" <<< "$c")
		apps=$(grep -c "Application type: *'usim" <<< "$c")
		[ "$apps" -ge "$present" ] && break
		sleep 1
	done

	# ModemManager still has the old state just after the tray came out:
	# remember which card was selected.
	if [ -n "$two" ] && [ "$present" -lt 2 ]; then
		slot=$(mmcli -m any -K 2>/dev/null | sed -n 's/^modem.generic.primary-sim-slot *: *\([12]\)$/\1/p')
		[ -n "$slot" ] && echo "$slot" > /var/lib/munch-modem/primary-slot
	fi
	[ "$present" -eq 2 ] && two=1 || two=

	grep -q "Application state: 'detected'" <<< "$c" || return
	echo "$present card(s) present, not all set up"
	$D/sim-provision && systemctl restart ModemManager.service
}

check
while IFS= read -r _; do
	# one event is several lines, and a tray with two cards several events
	while IFS= read -r -t 1 _; do :; done
	check
done < <(exec qmicli -d $DEV --uim-monitor-slot-status)
echo "lost the modem"
exit 1
