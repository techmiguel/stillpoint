#!/usr/bin/env python3
"""Generates the project files that Simplicity Studio's project generator (SLC)
would write for this build, using the SDK's own templates and default
configuration headers:

  * linker script        from platform/common/toolchain/cortexm/gcc/s2/linkerfile.ld.jinja
  * SPIDRV instance code from platform/emdrv/spidrv/init/*.jinja       (instance "radar", EUSART1)
  * IOStream instance    from platform/service/iostream/init/*.jinja    (instance "vcom", EUSART0)
  * config/              copies of the SDK default configuration headers with the
                         values listed in OVERRIDES (an SLC project keeps the same
                         copies in its config/ folder)
  * sl_component_catalog.h and RTE_Components.h

SLC itself is not used because it is distributed behind a Silicon Labs account;
every template and default it would use comes from the pinned SDK checkout.

Usage: gen_project.py <simplicity_sdk dir> <output dir>
Every override must match a #define in the copied header, so a change of names
in a newer SDK fails here instead of being silently ignored.
"""
import pathlib
import re
import shutil
import sys

import jinja2

SDK = pathlib.Path(sys.argv[1]).resolve()
OUT = pathlib.Path(sys.argv[2]).resolve()

# Memory of the MGM260PB32VNA, from platform/Device/component/mgm260pb32vna.slcc
DEVICE = {
    "device_flash_addr": [134217728],
    "device_flash_size": [3276800],
    "device_flash_page_size": [8192],
    "device_ram_addr": [536870912],
    "device_ram_size": [524288],
}

COMPONENTS = [
    "clock_manager", "device_init", "dmadrv", "emlib_core", "freertos", "freertos_kernel",
    "gpio", "gpiointerrupt", "interrupt_manager", "iostream", "iostream_eusart", "iostream_uart_common",
    "kernel", "nvm3_default", "nvm3_lib", "sleeptimer", "spidrv", "spidrv_eusart", "udelay",
]

# (destination name, SDK source path, {macro: value}, pin block or None)
CONFIGS = [
    ("FreeRTOSConfig.h", "util/third_party/freertos/config/series2/FreeRTOSConfig.h", {
        # radar task (2048 words = 8 KiB stack) + idle + timer task + semaphore
        "configTOTAL_HEAP_SIZE": "((size_t)16384)",
    }, None),
    ("sl_spidrv_eusart_radar_config.h",
     "platform/emdrv/spidrv/config/eusart/sl_spidrv_eusart_inst_config.h", {
         # docs: port README step 3 and radar_pins.h (CS driven as a GPIO by the driver hooks)
         "SL_SPIDRV_EUSART_RADAR_BITRATE": "12000000",
         "SL_SPIDRV_EUSART_RADAR_CS_CONTROL": "spidrvCsControlApplication",
     }, [
         ("PERIPHERAL", "EUSART1"), ("PERIPHERAL_NO", "1"),
         ("TX_PORT", "SL_GPIO_PORT_A"), ("TX_PIN", "8"),      # MOSI PA08
         ("RX_PORT", "SL_GPIO_PORT_C"), ("RX_PIN", "0"),      # MISO PC00
         ("SCLK_PORT", "SL_GPIO_PORT_A"), ("SCLK_PIN", "7"),  # SCLK PA07
     ]),
    ("sl_iostream_eusart_vcom_config.h",
     "platform/service/iostream/config/s2/sl_iostream_eusart_inst_config.h", {
         "SL_IOSTREAM_EUSART_VCOM_BAUDRATE": "3000000",
         "SL_IOSTREAM_EUSART_VCOM_RX_BUFFER_SIZE": "128",
     }, [
         ("PERIPHERAL", "EUSART0"), ("PERIPHERAL_NO", "0"),
         ("TX_PORT", "SL_GPIO_PORT_A"), ("TX_PIN", "6"),      # MCU TX -> CP2102N RXD
         ("RX_PORT", "SL_GPIO_PORT_A"), ("RX_PIN", "5"),      # MCU RX <- CP2102N TXD
     ]),
    ("nvm3_config.h", "platform/emdrv/nvm3/config/nvm3_config.h", {}, None),
    ("spidrv_config.h", "platform/emdrv/spidrv/config/spidrv_config.h", {}, None),
    ("dmadrv_config.h", "platform/emdrv/dmadrv/config/s2_8ch/dmadrv_config.h", {}, None),
    ("nvm3_default_config.h", "platform/emdrv/nvm3/config/s2/nvm3_default_config.h", {}, None),
    ("sl_sleeptimer_config.h", "platform/service/sleeptimer/config/sl_sleeptimer_config.h", {}, None),
    ("sl_core_config.h", "platform/common/config/sl_core_config.h", {}, None),
]
# Copied as they are (module clock tree and oscillators, device init).
CONFIG_DIRS = [
    "hardware/module/config/MGM260PB32VNA",
    "platform/service/device_init/config/s2",
]


def render(template: str, dest: str, **ctx):
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(SDK)), keep_trailing_newline=True,
                             extensions=["jinja2.ext.do"])
    text = env.get_template(template).render(component_catalog=COMPONENTS, **ctx)
    (OUT / dest).write_text(text)


def set_define(text: str, macro: str, value: str, name: str) -> str:
    pat = re.compile(r"^(#define\s+%s\s+).*$" % re.escape(macro), re.M)
    if not pat.search(text):
        sys.exit(f"gen_project: {macro} not found in {name}")
    return pat.sub(lambda m: m.group(1) + value, text, count=1)


def copy_config(dest, src, overrides, pins):
    text = (SDK / src).read_text()
    inst = re.search(r"sl_\w+_(\w+)_config\.h", dest)
    if "INSTANCE" in text and inst:                 # instance template: same rename as SLC
        text = text.replace("INSTANCE", inst.group(1).upper())
    for macro, value in overrides.items():
        text = set_define(text, macro, value, dest)
    if pins:
        m = re.search(r"// \$\[(\w+)\]\n(.*?)// \[\1\]\$", text, re.S)
        if not m:
            sys.exit(f"gen_project: no pin block in {dest}")
        prefix = m.group(1).split("_", 1)[1]        # e.g. SL_SPIDRV_EUSART_RADAR
        block = "".join(f"#define {prefix}_{k:<16} {v}\n" for k, v in pins)
        text = text[:m.start(2)] + block + text[m.end(2):]
    (OUT / "config" / dest).write_text(text)


def main():
    (OUT / "config").mkdir(parents=True, exist_ok=True)
    for d in CONFIG_DIRS:
        for f in sorted((SDK / d).glob("*.h")):
            shutil.copy(f, OUT / "config" / f.name)
    for c in CONFIGS:
        copy_config(*c)

    render("platform/common/toolchain/cortexm/gcc/s2/linkerfile.ld.jinja", "linkerfile.ld",
           rodata_sections=[], bootloader_size=[0], **DEVICE)
    # Same script with 16x the RAM, only to measure an image that does not fit:
    # every section keeps its size, so the report can say by how much it overflows.
    big = dict(DEVICE, device_ram_size=[DEVICE["device_ram_size"][0] * 16])
    render("platform/common/toolchain/cortexm/gcc/s2/linkerfile.ld.jinja", "linkerfile_measure.ld",
           rodata_sections=[], bootloader_size=[0], **big)
    spi = {"spidrv_instances": [], "spidrv_usart_instances": [], "spidrv_eusart_instances": ["radar"]}
    render("platform/emdrv/spidrv/init/sl_spidrv_init.c.jinja", "sl_spidrv_init.c", **spi)
    render("platform/emdrv/spidrv/init/sl_spidrv_instances.h.jinja", "sl_spidrv_instances.h", **spi)
    io = {"iostream_eusart_instances": ["vcom"], "enable_config_over_swo": False,
          "iostream_instance_info": [{"include": "sl_iostream_init_eusart_instances.h",
                                      "handler": "sl_iostream_instance_vcom_info"}]}
    for t in ("sl_iostream_init_eusart_instances.c", "sl_iostream_init_eusart_instances.h",
              "sl_iostream_handles.c", "sl_iostream_handles.h"):
        render(f"platform/service/iostream/init/{t}.jinja", t, **io)

    catalog = "".join(f"#define SL_CATALOG_{c.upper()}_PRESENT\n" for c in COMPONENTS)
    (OUT / "sl_component_catalog.h").write_text(
        "#ifndef SL_COMPONENT_CATALOG_H\n#define SL_COMPONENT_CATALOG_H\n" + catalog + "#endif\n")
    (OUT / "RTE_Components.h").write_text(
        "#ifndef RTE_COMPONENTS_H\n#define RTE_COMPONENTS_H\n"
        "#define CMSIS_device_header \"em_device.h\"\n"
        "#define RTE_RTOS_FreeRTOS_CORE\n#define RTE_RTOS_FreeRTOS_CONFIG_RTOS2\n"
        "#define RTE_RTOS_FreeRTOS_EVENTGROUPS\n#define RTE_RTOS_FreeRTOS_TIMERS\n#endif\n")


if __name__ == "__main__":
    main()
