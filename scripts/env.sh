# Shared settings for the helper scripts. Source it, don't run it.
# Everything lives in its own work folder so it can't collide with any
# other pmbootstrap setup on the same machine.
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NM_HOME="${NM_HOME:-$HOME/nura-munch-dev}"
PMB_DIR="${PMB_DIR:-$NM_HOME/pmbootstrap}"
PMB_WORK="${PMB_WORK:-$NM_HOME/work}"
PMB_CFG="${PMB_CFG:-$NM_HOME/pmbootstrap.cfg}"
PMB_URL="${PMB_URL:-https://gitlab.nura.eco/nura/pmbootstrap.git}"
PMAPORTS="$PMB_WORK/cache_git/pmaports"
PACKAGES="device-xiaomi-munch firmware-xiaomi-munch linux-postmarketos-qcom-sm8250-munch modemmanager munch-modem callaudiod pulseaudio libcamera qsee-supplicant libfprint gnfc"

pmb() { python3 "$PMB_DIR/pmbootstrap.py" -c "$PMB_CFG" "$@"; }
