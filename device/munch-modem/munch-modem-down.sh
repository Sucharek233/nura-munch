#!/bin/sh
# Quiet the modem before a reboot or a restart. Cut off with its data path
# running it crashes, and then meets the next boot with a crash dump.
[ -e /dev/wwan0qmi0 ] || exit 0
for l in $(ls /sys/class/net | grep -E "^(qmapmux|rmnet)") mhi_hwip0; do
	ip link set "$l" down 2>/dev/null
done
timeout 8 qmicli -d qrtr://3 --dms-set-operating-mode=low-power
# time to store its settings, the EFS server is still running
sleep 2
exit 0
