#!/bin/sh
# Put the SDX55's firmware and NV where the Sahara/EFS servers expect them.
#
# Both come from this phone's own partitions. The efs images hold its IMEI and
# calibration: they are only ever READ here, and must never be published.
# What the modem writes back goes to /var/lib/munch-modem, not to flash.
set -eu
FW=/lib/firmware/qcom/sdx55m
RPROC_FW=/lib/firmware/qcom/sm8250/xiaomi/munch
MNT=/run/munch-modem-fw
part() {
	for p in "$@"; do
		[ -e "/dev/disk/by-partlabel/$p" ] && { echo "/dev/disk/by-partlabel/$p"; return; }
	done
	echo "partition not found: $*" >&2; return 1
}

if ! [ -s "$FW/qdsp6sw.mbn" ] || ! [ -s "$FW/sbl1.mbn" ] || ! [ -d "$RPROC_FW/modem_pr" ]; then
	mkdir -p "$MNT" "$FW" "$RPROC_FW"
	mount -t vfat -o ro "$(part modem_a modem_b)" "$MNT"
	trap 'umount "$MNT"' EXIT
	cp -f "$MNT"/image/sdx55m/* "$FW"/
	cp -rf "$MNT"/image/modem_pr "$RPROC_FW"/
	echo "firmware copied from the modem partition"
fi
[ -s "$FW/zeros_1sector.bin" ] || head -c 512 /dev/zero > "$FW/zeros_1sector.bin"

# Fresh copy on every boot, so Android's latest NV is used.
umask 077
for n in 1 2 3; do
	dd if="$(part "mdm1m9kefs$n")" of="$FW/efs${n}_real.bin.tmp" bs=1M status=none
	mv "$FW/efs${n}_real.bin.tmp" "$FW/efs${n}_real.bin"
done
chmod 600 "$FW"/efs*_real.bin
