#!/usr/bin/env bash
# Fetches the pinned Silicon Labs Simplicity SDK (sources only, sparse) and the
# Infineon BGT60TRxx driver into $1 (default: ./deps). Both are public on GitHub.
set -euo pipefail

SSDK_TAG=v2025.6.3          # github.com/SiliconLabs/simplicity_sdk
BGT_TAG=release-v1.1.0      # github.com/Infineon/sensor-xensiv-bgt60trxx (Apache-2.0)

DEST=${1:-deps}
mkdir -p "$DEST"

if [ ! -d "$DEST/simplicity_sdk/.git" ]; then
  git clone --quiet --filter=blob:none --no-checkout --depth 1 --branch "$SSDK_TAG" \
    https://github.com/SiliconLabs/simplicity_sdk "$DEST/simplicity_sdk"
fi
git -C "$DEST/simplicity_sdk" sparse-checkout set \
  platform/CMSIS platform/common platform/driver/gpio platform/emlib platform/peripheral \
  platform/Device/SiliconLabs/MGM26 platform/Device/component \
  hardware/module/config/MGM260PB32VNA \
  platform/emdrv/common platform/emdrv/dmadrv platform/emdrv/gpiointerrupt \
  platform/emdrv/nvm3 platform/emdrv/spidrv \
  platform/service/clock_manager platform/service/device_init \
  platform/service/device_manager platform/service/interrupt_manager \
  platform/service/iostream platform/service/sleeptimer platform/service/udelay \
  util/third_party/freertos
git -C "$DEST/simplicity_sdk" checkout --quiet "$SSDK_TAG"

if [ ! -d "$DEST/sensor-xensiv-bgt60trxx/.git" ]; then
  git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$BGT_TAG" \
    https://github.com/Infineon/sensor-xensiv-bgt60trxx "$DEST/sensor-xensiv-bgt60trxx"
fi

echo "simplicity_sdk $SSDK_TAG $(git -C "$DEST/simplicity_sdk" rev-parse --short HEAD)"
echo "sensor-xensiv-bgt60trxx $BGT_TAG $(git -C "$DEST/sensor-xensiv-bgt60trxx" rev-parse --short HEAD)"
