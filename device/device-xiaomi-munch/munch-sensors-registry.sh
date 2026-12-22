#!/bin/sh
# Copy the sensor registry (this phone's factory calibration) from its own
# persist partition to /var/lib/munch-sensors/registry, where hexagonrpcd
# serves it to the sensor DSP (SLPI).
#
# persist is mounted read-only with "noload" (no ext4 journal replay), so
# nothing on it is ever written. If anything fails, the previous copy (or an
# empty directory) is kept and sensors may lack calibration, nothing worse.
set -u

dev=/dev/disk/by-partlabel/persist
base=/var/lib/munch-sensors
dst=$base/registry

mkdir -p "$dst"

if [ ! -b "$dev" ]; then
	echo "munch-sensors-registry: no persist partition, keeping current registry"
	exit 0
fi

mnt=$(mktemp -d /run/munch-persist.XXXXXX) || exit 0
new=
cleanup() {
	mountpoint -q "$mnt" && umount "$mnt"
	rmdir "$mnt" 2>/dev/null
	[ -n "$new" ] && rm -rf "$new"
}
trap cleanup EXIT

if ! mount -t ext4 -o ro,noload,nodev,nosuid,noexec "$dev" "$mnt"; then
	echo "munch-sensors-registry: cannot mount persist read-only, keeping current registry"
	exit 0
fi

src=$mnt/sensors/registry/registry
if [ ! -d "$src" ] || [ -z "$(ls -A "$src")" ]; then
	echo "munch-sensors-registry: no registry on persist, keeping current registry"
	exit 0
fi

new=$(mktemp -d "$base/.registry.XXXXXX") || exit 0
cp -R "$src/." "$new/" || exit 0
# hexagonrpcd runs as user fastrpc and only needs to read these
chown -R root:root "$new"
find "$new" -type d -exec chmod 755 {} +
find "$new" -type f -exec chmod 644 {} +

rm -rf "$dst.old"
mv "$dst" "$dst.old" && mv "$new" "$dst" && rm -rf "$dst.old"
new=
echo "munch-sensors-registry: copied $(ls "$dst" | wc -l) registry files from persist"
