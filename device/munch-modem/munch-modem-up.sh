#!/bin/bash
# Bring the flashless SDX55 up from a cold boot. Based on the POCO F3 (alioth)
# modem-up.sh. The order matters:
#   - tqftpserv must be serving before the modem starts;
#   - mhi_wwan_ctrl must be loaded before mhi_pci_generic;
#   - the Sahara and EFS servers must be waiting when the modem asks.
set -u
D=/usr/libexec/munch-modem
DEV=qrtr://3
EP_IFACE=4
export MODEM_LOG=/var/log/munch-modem.log
log() { echo "[$(date +%T)] $*" | tee -a "$MODEM_LOG"; }
q() { timeout 20 qmicli -d $DEV "$@"; }

mkdir -p /readwrite /var/lib/munch-modem
: > "$MODEM_LOG"
[ -s /lib/firmware/qcom/sdx55m/sbl1.mbn ] || { log "sbl1.mbn is missing"; exit 1; }

for m in qrtr_mhi mhi_wwan_ctrl mhi_net rmnet; do modprobe $m || log "modprobe $m failed"; done

# A warm reboot does not reset the modem. If it crashed on the way down it first
# hands over its dump, gets reset by the Sahara server and then has to be found
# on PCIe again. Any other failed start gets the same treatment.
EP=/sys/bus/pci/devices/0002:01:00.0
for try in 1 2 3; do
	log "starting firmware servers (try $try)"
	SAHARA_LOG=/var/log/munch-modem-sahara.log
	: > "$SAHARA_LOG"
	# large writes are much faster; go back to 1 KB if they did not work
	[ $try -eq 1 ] || export SAHARA_CHUNK=0x400
	setsid python3 -u $D/sahara-srv.py >> "$SAHARA_LOG" 2>&1 &
	sahara=$!
	setsid python3 -u $D/efs-srv.py >> "$MODEM_LOG" 2>&1 &
	efs=$!
	sleep 1

	log "powering the modem up"
	modprobe mhi_pci_generic sdx_health=0 sdx_rpm=0
	[ -e $EP ] || echo 1 > /sys/bus/pci/rescan
	for _ in $(seq 1 60); do
		[ -e /dev/wwan0qmi0 ] && break 2
		grep -q "RESET_RESP: the modem restarts" "$SAHARA_LOG" && break
		sleep 1
	done

	log "no mission mode; last from the modem: $(tail -n 1 "$SAHARA_LOG" | cut -c1-120)"
	kill $sahara $efs 2>/dev/null
	sleep 3
	[ -e $EP ] && echo 1 > $EP/remove
	sleep 2
done
[ -e /dev/wwan0qmi0 ] || { log "modem never reached mission mode"; exit 1; }
log "mission mode reached"

for _ in $(seq 1 30); do q --dms-get-operating-mode >/dev/null 2>&1 && break; sleep 2; done
log "enabling the radio"
q --dms-set-operating-mode=online >> "$MODEM_LOG" 2>&1

# The cards take a moment to show up; only provision by hand if they don't
# become ready on their own.
for _ in $(seq 1 15); do
	q --uim-get-card-status 2>/dev/null | grep -q "Application state: 'ready'" && break
	sleep 2
done
$D/sim-provision || true

for _ in $(seq 1 20); do
	q --nas-get-serving-system 2>/dev/null | grep -q "'registered'" && break
	sleep 3
done
log "registration: $(q --nas-get-serving-system 2>/dev/null | grep -m1 'Registration state' | tr -d '\t')"

log "preparing the data path"
q --dpm-open-port="hw-data-ep-type=pcie,hw-data-ep-iface-number=$EP_IFACE,hw-data-rx-id=101,hw-data-tx-id=100" >> "$MODEM_LOG" 2>&1
q --wda-set-data-format="link-layer-protocol=raw-ip,ul-protocol=qmap,dl-protocol=qmap,dl-datagram-max-size=31744,dl-max-datagrams=32,ep-type=pcie,ep-iface-number=$EP_IFACE" >> "$MODEM_LOG" 2>&1
ip link set mhi_hwip0 up
ip link show rmnet0 >/dev/null 2>&1 || ip link add rmnet0 link mhi_hwip0 type rmnet mux_id 1
ip link set rmnet0 up mtu 1500

# The modem starts with GPS locked and answers "GeneralError" to starting it.
# This only allows it, it stays off until something asks for a position.
q --loc-set-engine-lock=none >> "$MODEM_LOG" 2>&1 || log "GPS stays locked"

# At boot ModemManager is ordered after us (drop-in) and starts now. If this
# is a manual run it is already up and has to look again; not blocking, since
# that job waits for this script to finish.
systemctl --no-block try-restart ModemManager
log "modem ready"
