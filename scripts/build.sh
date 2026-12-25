#!/bin/bash
# Build packages and/or images.
#   scripts/build.sh kernel     build the kernel package
#   scripts/build.sh checksum   refresh sha512sums of all our packages
#   scripts/build.sh image      build all packages, install, export to out/
set -euo pipefail
. "$(dirname "$0")/env.sh"

# a voltage between two regulator steps means a phone that does not boot
[ "${1:-image}" = checksum ] || python3 "$REPO/scripts/check-regulators.py"

case "${1:-image}" in
kernel)
	pmb -y build --force linux-postmarketos-qcom-sm8250-munch ;;
checksum)
	for p in $PACKAGES; do pmb checksum "$p"; done ;;
image)
	for p in $PACKAGES; do pmb -y build --force "$p"; done
	pmb -y install --password "${PASSWORD:-147147}"
	pmb export
	mkdir -p "$REPO/out"
	cp -L /tmp/postmarketOS-export/boot.img "$REPO/out/boot-xiaomi-munch.img"
	cp -L /tmp/postmarketOS-export/xiaomi-munch.img "$REPO/out/rootfs-xiaomi-munch.img"
	ls -la "$REPO/out" ;;
*)
	echo "usage: $0 kernel|checksum|image" >&2; exit 1 ;;
esac
