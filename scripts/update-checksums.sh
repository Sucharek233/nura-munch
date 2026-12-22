#!/bin/bash
# Rewrite the sha512sums= block of our APKBUILDs without pmbootstrap
# (no sudo / chroot needed). Remote sources are downloaded once into
# $NM_HOME/distfiles.
#   scripts/update-checksums.sh [package...]
set -euo pipefail
. "$(dirname "$0")/env.sh"
DIST="$NM_HOME/distfiles"
mkdir -p "$DIST"

for p in ${*:-$PACKAGES}; do
	dir="$REPO/device/$p"
	# Evaluate the APKBUILD's variables to get the expanded source list.
	sources=$(cd "$dir" && bash -c '. ./APKBUILD >/dev/null 2>&1; echo "$source"')
	sums=""
	for s in $sources; do
		if [[ "$s" == *://* ]]; then
			if [[ "$s" == *::* ]]; then name="${s%%::*}"; url="${s#*::}"
			else name="$(basename "$s")"; url="$s"; fi
			if [ ! -f "$DIST/$name" ]; then
				curl -fL --retry 3 -o "$DIST/$name.part" "$url"
				mv "$DIST/$name.part" "$DIST/$name"
			fi
			file="$DIST/$name"
		else
			name="$s"; file="$dir/$s"
		fi
		sums+="$(sha512sum "$file" | cut -d' ' -f1)  $name"$'\n'
	done
	python3 - "$dir/APKBUILD" "$sums" <<'EOF'
import re, sys
path, sums = sys.argv[1], sys.argv[2]
text = open(path).read()
text, n = re.subn(r'sha512sums="\n.*?"', 'sha512sums="\n' + sums + '"', text, flags=re.S)
assert n == 1, "no sha512sums block"
open(path, "w", newline="\n").write(text)
EOF
	echo "updated $p"
done
