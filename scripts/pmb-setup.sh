#!/bin/bash
# One-time (idempotent) setup: fetch pmbootstrap, write the config,
# init the work folder, and link this repo's packages into pmaports.
#   COPY=1 scripts/pmb-setup.sh   copy packages instead of symlinking (CI)
set -euo pipefail
. "$(dirname "$0")/env.sh"

mkdir -p "$NM_HOME"
if [ ! -d "$PMB_DIR/.git" ]; then
	git clone --depth=1 "$PMB_URL" "$PMB_DIR"
fi
# Alpine splits long "provides" lists since December 2026; drop this patch once
# pmbootstrap copes with it itself.
fix="$REPO/scripts/patches/pmbootstrap-apkindex-split-lists.patch"
if git -C "$PMB_DIR" apply --check "$fix" 2>/dev/null; then
	git -C "$PMB_DIR" apply "$fix"
fi

sed -e "s|@WORK@|$PMB_WORK|g" -e "s|@JOBS@|$(nproc)|g" \
	"$REPO/config/pmbootstrap.cfg" > "$PMB_CFG"

# init clones pmaports into the work folder; it asks questions even
# with a config present, so feed it defaults.
if [ ! -d "$PMAPORTS/.git" ]; then
	yes '' | pmb init >/dev/null || true
	# init rewrites the config: put ours back
	sed -e "s|@WORK@|$PMB_WORK|g" -e "s|@JOBS@|$(nproc)|g" \
		"$REPO/config/pmbootstrap.cfg" > "$PMB_CFG"
fi
test -d "$PMAPORTS/.git" || { echo "pmaports clone missing in $PMAPORTS" >&2; exit 1; }

dest="$PMAPORTS/device/testing"
mkdir -p "$dest"
for p in $PACKAGES; do
	rm -rf "${dest:?}/$p"
	# a package may exist only once: ours replaces the one from pmaports
	find "$PMAPORTS" -mindepth 2 -maxdepth 3 -type d -name "$p" \
		-not -path '*/.git/*' -exec rm -rf {} +
	if [ "${COPY:-0}" = 1 ]; then
		cp -a "$REPO/device/$p" "$dest/"
	else
		ln -s "$REPO/device/$p" "$dest/$p"
	fi
done
echo "pmbootstrap ready: $(pmb --version)"
echo "packages linked into $dest"
