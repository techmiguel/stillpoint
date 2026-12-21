# EFR32MG26 build check (Simplicity SDK, no Matter)

Builds the port against the real Silicon Labs Simplicity SDK and measures flash
and RAM with the linker. CI runs it on every push
([`.github/workflows/efr32-build.yml`](../../../../.github/workflows/efr32-build.yml)),
at `-Os` and `-O2`; the job summary and the `efr32mg26-build-*` artifact carry the
report (`memory.md`) and the linker maps. The job fails when the image does not fit
the module's flash or RAM, or does not link with the device memory map.

**What is built:** the whole radar path that the product runs, with Matter replaced
by a stand-in: `firmware/src` (DSP, tracking, int8 classifier, decision),
`radar_port.c` (Infineon driver over SPIDRV on EUSART1, FIFO interrupt, radar task),
`diag_uart.c` (COBS over the VCOM EUSART), `cfg_store.c` (NVM3), FreeRTOS, and the
SDK drivers and services they use, for the MGM260PB32VNA (the rev A module). The
project's own code builds with `-Wall -Wextra -Werror`.

**What is not:** `matter_bridge.cpp`, `app_radar_init.cpp` and the ZAP cluster
(Matter is the next step); the real `radar_settings.h` from Radar Fusion GUI
(`placeholder/radar_settings.h` carries only the frame dimensions and the band, with
an all-zero register list, so `main.c` refuses to build with it outside this check).
Nothing here has run on a board: the image is for measuring, never for flashing.

## Run it

```bash
sudo apt-get install gcc-arm-none-eabi libnewlib-arm-none-eabi python3-jinja2
./fetch_deps.sh deps            # Simplicity SDK v2025.6.3 (sparse) + BGT60TRxx driver release-v1.1.0
make -j                         # build/Os/memory.md
make -j OPT=-O2                 # build/O2/memory.md
```

## How it replaces Simplicity Studio

The SDK's project generator (SLC) is distributed behind a Silicon Labs account, so
CI cannot download it. `gen_project.py` writes what SLC would, from the SDK's own
files: the GCC linker script (`platform/common/toolchain/cortexm/gcc/s2/linkerfile.ld.jinja`
with the device memory from `mgm260pb32vna.slcc`), the SPIDRV and IOStream instance
code (the SDK's `init/*.jinja` templates), and `config/` copies of the SDK's default
configuration headers with the few values this project sets (SPI pins and 12 MHz,
VCOM pins and 3 Mbaud, FreeRTOS heap). Every override must match a `#define` in the
SDK header, so a renamed option in a newer SDK fails the build instead of being
ignored. `main.c` calls the start-up functions directly instead of the generated
`sl_main` event handlers.

Differences from a Studio project that matter when moving to the kit: the clock and
power-manager set-up is the SDK default for the module (no power manager, no
tickless idle), and the FreeRTOS heap is a fixed 16 KiB (`heap_4`) instead of the
memory manager.

## Memory: two links

1. With the device's real memory map (`linkerfile.ld`): the result is recorded in
   `link_device.status`.
2. With `linkerfile_measure.ld`, the same script with 16× the RAM, so an image that
   does not fit can still be measured section by section. Any error other than
   running out of memory fails here.

`mem_report.py` reads the second map: flash is code, constants and initial data
(plus the 40 KiB that NVM3 reserves at the end of flash); RAM is `.data`, `.bss`,
the 4 KiB main stack and the FreeRTOS heap. The heap that the SDK script gives to
whatever RAM is left is not counted.
