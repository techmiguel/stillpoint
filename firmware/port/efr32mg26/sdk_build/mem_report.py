#!/usr/bin/env python3
"""Flash and RAM report from the GNU ld map of the build check.

Usage: mem_report.py <build dir> <optimisation flag>

Reads stillpoint_measure.map (same layout as the device map, larger RAM so an
image that does not fit can still be measured) and link_device.status (result
of the link with the device's real memory map). Prints Markdown.
"""
import pathlib
import re
import sys
from collections import defaultdict

OUT = pathlib.Path(sys.argv[1])
OPT = sys.argv[2]

RAM_BASE, RAM_SIZE = 0x20000000, 512 * 1024          # MGM260PB32VNA
FLASH_BASE, FLASH_SIZE = 0x08000000, 3200 * 1024
FLASH_PAGE = 8 * 1024                                 # last page kept for tokens by the SDK script
RAM_ESTIMATE = 140 * 1024                             # docs/architecture.md, radar chain without Matter

NO_RAM_COST = {".heap", ".memory_manager_heap"}       # the SDK script gives the heap whatever is left


CHAIN = "Radar chain (firmware/src: DSP, tracking, NN, decision)"
# Objects defined in the port layer that belong to a functional block.
BY_SYMBOL = {
    "s_app": CHAIN,                                   # rf_app_t: DSP, tracker and track windows
    "s_packed": "Radar frame buffers (port: packed FIFO bytes, ADC frame)",
    "s_adc": "Radar frame buffers (port: packed FIFO bytes, ADC frame)",
    "s_no_words": "Radar frame buffers (port: packed FIFO bytes, ADC frame)",
}


def category(path: str, sym: str) -> str:
    p = path.replace("\\", "/")
    if "/app/" in p and sym in BY_SYMBOL:
        return BY_SYMBOL[sym]
    if "/app/" in p:
        name = p.rsplit("/", 1)[-1]
        if name in ("radar_port.o", "diag_uart.o", "cfg_store.o"):
            return "Port layer (radar_port, diag_uart, cfg_store)"
        if name in ("main.o", "matter_stub.o"):
            return "Build-check harness (main, Matter stand-in, main stack)"
        return CHAIN
    if "/bgt/" in p:
        return "Infineon BGT60TRxx driver"
    if "/gen/" in p:
        return "Generated instances (SPIDRV, IOStream)"
    if "freertos" in p:
        if sym == "ucHeap":
            return "FreeRTOS heap (task stacks, semaphore)"
        return "FreeRTOS kernel"
    if "/sdk/" in p:
        return "Silicon Labs SDK (drivers, services, start-up)"
    return "C library and compiler runtime"


def parse(map_path: pathlib.Path):
    """Yields (output section, input section, address, size, file)."""
    lines = map_path.read_text().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("Linker script and memory map"))
    out_sec = None
    pending = None
    num = r"0x[0-9a-fA-F]+"
    for line in lines[start:]:
        m = re.match(r"^(\.[\w.]+|[a-z_]\w*)\s+(%s)\s+(%s)" % (num, num), line)
        if m and not line.startswith(" "):
            out_sec = m.group(1)
            continue
        m = re.match(r"^(\.[\w.]+|[a-z_]\w*)$", line)
        if m:
            out_sec = m.group(1)
            continue
        if pending:
            m = re.match(r"^\s+(%s)\s+(%s)\s+(\S+)" % (num, num), line)
            if m:
                yield out_sec, pending, int(m.group(1), 16), int(m.group(2), 16), m.group(3)
            pending = None
            continue
        m = re.match(r"^ (\*fill\*)\s+(%s)\s+(%s)" % (num, num), line)
        if m:
            yield out_sec, "*fill*", int(m.group(2), 16), int(m.group(3), 16), "alignment"
            continue
        m = re.match(r"^ ([.\w*][^\s]*)\s+(%s)\s+(%s)\s+(\S+)" % (num, num), line)
        if m:
            yield out_sec, m.group(1), int(m.group(2), 16), int(m.group(3), 16), m.group(4)
            continue
        m = re.match(r"^ ([.\w][^\s]*)$", line)
        if m:
            pending = m.group(1)


def kib(n: int) -> str:
    return f"{n / 1024:,.1f}"


def main():
    ram = defaultdict(int)
    flash = defaultdict(int)
    nvm = 0
    syms = []
    for out_sec, sec, addr, size, path in parse(OUT / "stillpoint_measure.map"):
        if size == 0 or out_sec is None:
            continue
        sym = re.sub(r"^\.(bss|data|text|rodata)\.", "", sec)
        sym = re.sub(r"\.\d+$", "", sym)                  # function-local statics: name.N
        cat = "Alignment padding" if path == "alignment" else category(path, sym)
        if out_sec == ".nvm":
            nvm += size
            continue
        if out_sec in NO_RAM_COST:
            continue
        if RAM_BASE <= addr < RAM_BASE + 16 * RAM_SIZE:
            ram[cat] += size
            if out_sec in (".data", "text_application_ram"):   # initial values live in flash too
                flash[cat] += size
            syms.append((size, f"{pathlib.Path(path).stem}.c: {sym}", cat))
        elif FLASH_BASE <= addr < FLASH_BASE + FLASH_SIZE:
            flash[cat] += size

    ram_total, flash_total = sum(ram.values()), sum(flash.values())
    flash_avail = FLASH_SIZE - FLASH_PAGE
    status = (OUT / "link_device.status").read_text().strip()
    fits = ram_total <= RAM_SIZE and flash_total + nvm <= flash_avail

    p = print
    p(f"## EFR32MG26 build check ({OPT}, no Matter)\n")
    p(f"Device: MGM260PB32VNA, {FLASH_SIZE // 1024} KiB flash, {RAM_SIZE // 1024} KiB RAM. "
      f"Link with the device memory map: **{status}**.\n")
    p("| | Used (KiB) | Available (KiB) | Use |")
    p("|---|---:|---:|---:|")
    p(f"| Flash (code + constants + initial data) | {kib(flash_total)} | {kib(flash_avail)} | "
      f"{100 * flash_total / flash_avail:.1f} % |")
    p(f"| Flash reserved for NVM3 (default size) | {kib(nvm)} | | |")
    p(f"| RAM, static (.data + .bss + main stack + FreeRTOS heap) | {kib(ram_total)} | {kib(RAM_SIZE)} | "
      f"{100 * ram_total / RAM_SIZE:.1f} % |")
    if ram_total > RAM_SIZE:
        p(f"\n**RAM does not fit: {kib(ram_total - RAM_SIZE)} KiB over the device, before Matter.**")
    else:
        p(f"\nRAM left for Matter (stack, Thread, its tasks and heap): **{kib(RAM_SIZE - ram_total)} KiB**.")
    p("\n| Block | Flash (KiB) | RAM (KiB) |")
    p("|---|---:|---:|")
    for cat in sorted(set(ram) | set(flash), key=lambda c: -(ram[c] + flash[c] / 8)):
        p(f"| {cat} | {kib(flash[cat])} | {kib(ram[cat])} |")
    chain = ram[CHAIN] + ram[BY_SYMBOL["s_adc"]]
    p(f"\nRadar chain + frame buffers RAM: {kib(chain)} KiB, against the {kib(RAM_ESTIMATE)} KiB estimated in "
      "docs/architecture.md.\n")
    p("Largest RAM objects:\n")
    p("| Object | Block | KiB |")
    p("|---|---|---:|")
    for size, sym, cat in sorted(syms, reverse=True)[:12]:
        p(f"| `{sym}` | {cat} | {kib(size)} |")
    p(f"\nFits the device: **{'yes' if fits else 'no'}**.")


if __name__ == "__main__":
    main()
