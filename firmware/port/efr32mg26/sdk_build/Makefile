# Build check of the EFR32MG26 port against the real Simplicity SDK (no Matter).
#
#   ./fetch_deps.sh deps                    # pinned SDK + Infineon driver
#   make SDK=deps/simplicity_sdk BGT=deps/sensor-xensiv-bgt60trxx
#   make ... OPT=-O2                        # same build at -O2
#
# Needs arm-none-eabi-gcc (newlib) and Python 3 with jinja2. Output in
# build/<opt>/: memory.md (flash/RAM report), the linker maps and logs.
# The radar register list is a placeholder (placeholder/radar_settings.h):
# the image is for measuring, never for flashing.

SDK ?= deps/simplicity_sdk
BGT ?= deps/sensor-xensiv-bgt60trxx
OPT ?= -Os
RADAR_SETTINGS_DIR ?= placeholder

CROSS ?= arm-none-eabi-
CC = $(CROSS)gcc
SIZE = $(CROSS)size

FW := ../../..
PORT := ..
OUT := build/$(subst -,,$(OPT))
GEN := $(OUT)/autogen

ARCH = -mcpu=cortex-m33 -mthumb -mfpu=fpv5-sp-d16 -mfloat-abi=hard -mcmse
DEFS = -DMGM260PB32VNA=1 -DSL_COMPONENT_CATALOG_PRESENT -DSTILLPOINT_BUILD_CHECK \
       -DconfigNUM_SDK_THREAD_LOCAL_STORAGE_POINTERS=2
CFLAGS_ALL = $(ARCH) $(OPT) -g -std=c11 -ffunction-sections -fdata-sections $(DEFS) $(INC) -MMD -MP
# The project's own code builds with the same warnings as the PC tests; SDK code
# keeps the SDK's own warning level.
STRICT = -Wall -Wextra -Werror

SDK_INC = \
  platform/Device/SiliconLabs/MGM26/Include platform/CMSIS/Core/Include platform/CMSIS/RTOS2/Include \
  platform/driver/gpio/inc \
  platform/common/inc platform/emlib/inc platform/peripheral/inc \
  platform/emdrv/common/inc platform/emdrv/dmadrv/inc platform/emdrv/dmadrv/inc/s2_signals \
  platform/emdrv/gpiointerrupt/inc platform/emdrv/nvm3/inc platform/emdrv/spidrv/inc \
  platform/service/clock_manager/inc platform/service/device_init/inc \
  platform/service/device_manager/inc platform/service/interrupt_manager/inc \
  platform/service/iostream/inc platform/service/sleeptimer/inc platform/service/udelay/inc \
  util/third_party/freertos/kernel/include util/third_party/freertos/cmsis/Include \
  util/third_party/freertos/kernel/portable/GCC/ARM_CM33_NTZ/non_secure

INC = -I$(GEN) -I$(GEN)/config -I$(RADAR_SETTINGS_DIR) -I. -I$(PORT) \
      -I$(FW)/include -I$(FW)/src -I$(BGT) $(addprefix -I$(SDK)/,$(SDK_INC))

SDK_SRC = \
  platform/Device/SiliconLabs/MGM26/Source/startup_mgm26.c \
  platform/Device/SiliconLabs/MGM26/Source/system_mgm26.c \
  platform/common/src/sl_assert.c platform/common/src/sl_core_cortexm.c \
  platform/common/src/sl_slist.c platform/common/src/sl_syscalls.c \
  platform/common/src/sl_cmsis_os2_common.c platform/common/src/sli_cmsis_os2_ext_task_register.c \
  platform/emlib/src/em_cmu.c platform/emlib/src/em_emu.c \
  platform/emlib/src/em_eusart.c platform/emlib/src/em_gpio.c platform/emlib/src/em_ldma.c \
  platform/emlib/src/em_msc.c platform/emlib/src/em_system.c platform/emlib/src/em_usart.c \
  platform/peripheral/src/sl_hal_eusart.c platform/peripheral/src/sl_hal_gpio.c \
  platform/peripheral/src/sl_hal_ldma.c platform/peripheral/src/sl_hal_sysrtc.c \
  platform/peripheral/src/sl_hal_system.c \
  platform/driver/gpio/src/sl_gpio.c \
  platform/emdrv/dmadrv/src/dmadrv.c platform/emdrv/gpiointerrupt/src/gpiointerrupt.c \
  platform/emdrv/spidrv/src/spidrv.c \
  platform/emdrv/nvm3/src/nvm3.c platform/emdrv/nvm3/src/nvm3_cache.c \
  platform/emdrv/nvm3/src/nvm3_default_common_linker.c \
  platform/emdrv/nvm3/src/nvm3_hal_flash.c platform/emdrv/nvm3/src/nvm3_lock.c \
  platform/emdrv/nvm3/src/nvm3_object.c platform/emdrv/nvm3/src/nvm3_page.c \
  platform/emdrv/nvm3/src/nvm3_utils.c \
  platform/service/clock_manager/src/sl_clock_manager.c \
  platform/service/clock_manager/src/sl_clock_manager_hal_s2.c \
  platform/service/clock_manager/src/sl_clock_manager_init.c \
  platform/service/clock_manager/src/sl_clock_manager_init_hal_s2.c \
  platform/service/device_init/src/sl_device_init_dcdc_s2.c \
  platform/service/device_init/src/sl_device_init_dpll_s2.c \
  platform/service/device_init/src/sl_device_init_emu_s2.c \
  platform/service/device_init/src/sl_device_init_hfxo_s2.c \
  platform/service/device_manager/src/sl_device_clock.c \
  platform/service/device_manager/src/sl_device_gpio.c \
  platform/service/device_manager/src/sl_device_peripheral.c \
  platform/service/device_manager/clocks/sl_device_clock_efr32xg26.c \
  platform/service/device_manager/devices/sl_device_peripheral_hal_efr32xg26.c \
  platform/service/interrupt_manager/src/sl_interrupt_manager_cortexm.c \
  platform/service/iostream/src/sl_iostream.c platform/service/iostream/src/sl_iostream_eusart.c \
  platform/service/iostream/src/sl_iostream_uart.c \
  platform/service/sleeptimer/src/sl_sleeptimer.c \
  platform/service/sleeptimer/src/sl_sleeptimer_hal_sysrtc.c \
  util/third_party/freertos/kernel/event_groups.c util/third_party/freertos/kernel/list.c \
  util/third_party/freertos/kernel/queue.c util/third_party/freertos/kernel/stream_buffer.c \
  util/third_party/freertos/kernel/tasks.c util/third_party/freertos/kernel/timers.c \
  util/third_party/freertos/kernel/portable/GCC/ARM_CM33_NTZ/non_secure/port.c \
  util/third_party/freertos/kernel/portable/GCC/ARM_CM33_NTZ/non_secure/portasm.c \
  util/third_party/freertos/kernel/portable/MemMang/heap_4.c \
  util/third_party/freertos/cmsis/Source/cmsis_os2.c

# Project code: the portable chain, the port (without Matter) and this harness.
APP_SRC = \
  $(FW)/src/app.c $(FW)/src/bgt60_frame.c $(FW)/src/cobs.c $(FW)/src/decision.c \
  $(FW)/src/dsp.c $(FW)/src/features_pack.c $(FW)/src/nn.c $(FW)/src/rf_fft.c \
  $(FW)/src/room_cfg.c $(FW)/src/tracker.c \
  $(PORT)/radar_port.c $(PORT)/diag_uart.c $(PORT)/cfg_store.c \
  main.c matter_stub.c

GEN_SRC = sl_spidrv_init.c sl_iostream_init_eusart_instances.c sl_iostream_handles.c

SDK_OBJ = $(patsubst %.c,$(OUT)/sdk/%.o,$(SDK_SRC))
BGT_OBJ = $(OUT)/bgt/xensiv_bgt60trxx.o
APP_OBJ = $(patsubst %.c,$(OUT)/app/%.o,$(notdir $(APP_SRC)))
GEN_OBJ = $(patsubst %.c,$(OUT)/gen/%.o,$(GEN_SRC))
OBJ = $(SDK_OBJ) $(BGT_OBJ) $(APP_OBJ) $(GEN_OBJ)

STAMP = $(OUT)/link.stamp

vpath %.c $(FW)/src $(PORT) .

.PHONY: all clean
all: $(OUT)/memory.md

$(GEN)/linkerfile.ld: gen_project.py
	python3 gen_project.py $(SDK) $(GEN)
$(addprefix $(GEN)/,$(GEN_SRC)): $(GEN)/linkerfile.ld

$(OUT)/sdk/%.o: $(SDK)/%.c | $(GEN)/linkerfile.ld
	@mkdir -p $(dir $@)
	@echo "  CC $(notdir $<)"
	@$(CC) $(CFLAGS_ALL) -c $< -o $@

$(OUT)/bgt/%.o: $(BGT)/%.c | $(GEN)/linkerfile.ld
	@mkdir -p $(dir $@)
	@echo "  CC $(notdir $<)"
	@$(CC) $(CFLAGS_ALL) $(STRICT) -c $< -o $@

$(OUT)/gen/%.o: $(GEN)/%.c | $(GEN)/linkerfile.ld
	@mkdir -p $(dir $@)
	@echo "  CC $(notdir $<)"
	@$(CC) $(CFLAGS_ALL) -c $< -o $@

$(OUT)/app/%.o: %.c | $(GEN)/linkerfile.ld
	@mkdir -p $(dir $@)
	@echo "  CC $(notdir $<)"
	@$(CC) $(CFLAGS_ALL) $(STRICT) -c $< -o $@

LDFLAGS = $(ARCH) --specs=nano.specs --specs=nosys.specs -Wl,--gc-sections

# 1) Link with the device's real memory map. Today this fails because static
#    RAM exceeds the MGM260P's 512 KiB; the result is recorded, not fatal.
# 2) Link with the measurement script (same layout, larger RAM) to get the size
#    of every section. Any other link error (undefined symbol, etc.) fails here.
$(STAMP): $(OBJ) $(GEN)/linkerfile.ld
	@echo "  LD stillpoint_check.elf (device memory map)"
	@$(CC) $(LDFLAGS) -T$(GEN)/linkerfile.ld -Wl,-Map=$(OUT)/stillpoint_check.map \
	  -o $(OUT)/stillpoint_check.elf $(OBJ) -lm > $(OUT)/link_device.log 2>&1 \
	  && echo ok > $(OUT)/link_device.status || echo failed > $(OUT)/link_device.status
	@echo "  device link result (recorded in memory.md, not fatal):"
	@sed 's/^/    /' $(OUT)/link_device.log
	@echo "  LD stillpoint_measure.elf (measurement map)"
	@$(CC) $(LDFLAGS) -T$(GEN)/linkerfile_measure.ld -Wl,-Map=$(OUT)/stillpoint_measure.map \
	  -o $(OUT)/stillpoint_measure.elf $(OBJ) -lm
	@touch $@

$(OUT)/memory.md: $(STAMP) mem_report.py
	python3 mem_report.py $(OUT) "$(OPT)" > $@
	@cat $@

clean:
	rm -rf build

-include $(OBJ:.o=.d)
