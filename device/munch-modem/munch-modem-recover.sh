#!/bin/bash
# The modem fell back to its boot loader (/dev/wwan0firehose0 came back while
# munch-modem was up): it crashed. Take its dump, which is also what it waits
# for, reset it, find it again on PCIe and bring it up like at boot.
set -u
D=/usr/libexec/munch-modem
LOG=/var/log/munch-modem-recover.log
EP=/sys/bus/pci/devices/0002:01:00.0
log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }

# The port also shows up during every normal start.
[ "$(systemctl is-active munch-modem.service)" = active ] || exit 0
[ -e /dev/wwan0qmi0 ] && exit 0

log "modem crashed, restarting it"
systemctl stop ModemManager.service munch-modem.service
timeout 40 python3 -u $D/sahara-srv.py --dump > /var/log/munch-modem-crash.log 2>&1
reason=$(grep -haoE "[A-Za-z0-9_:]+\.c:[0-9]+:[[:print:]]{0,120}" \
	/var/lib/munch-modem/mdmdump/OCIMEM.BIN 2>/dev/null | head -1)
log "crash reason: ${reason:-unknown}"
sleep 2

[ -e $EP ] && echo 1 > $EP/remove
sleep 1
systemctl --no-block start munch-modem.service ModemManager.service
# the Sahara server has to be listening when the modem shows up
for _ in $(seq 1 20); do pgrep -f "$D/sahara-srv.py" >/dev/null && break; sleep 0.5; done
sleep 1
echo 1 > /sys/bus/pci/rescan
log "modem found again, starting it"
