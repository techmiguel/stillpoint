/* Build check of the EFR32MG26 port against the real Simplicity SDK, without
 * Matter. Brings the chip up the way the SDK's start-up code does, then starts
 * the same radar path the product uses: radar_port.c (Infineon driver over
 * SPIDRV/EUSART1, FIFO interrupt, radar task), the portable chain in
 * firmware/src (DSP, tracking, int8 classifier, decision), diag_uart.c (COBS
 * over the VCOM EUSART) and cfg_store.c (room configuration in NVM3).
 *
 * The outputs go to rf_matter_publish() in matter_stub.c instead of Matter.
 * Its purpose is to measure flash and RAM with the linker; it has not run on a
 * board. */
#include <stddef.h>
#include <stdint.h>

#include "FreeRTOS.h"
#include "em_chip.h"
#include "nvm3_default.h"
#include "sl_clock_manager.h"
#include "sl_clock_manager_init.h"
#include "sl_device_init_dcdc.h"
#include "sl_device_init_dpll.h"
#include "sl_device_init_emu.h"
#include "sl_device_init_hfxo.h"
#include "sl_iostream.h"
#include "sl_iostream_init_eusart_instances.h"
#include "sl_sleeptimer.h"
#include "sl_spidrv_instances.h"
#include "dmadrv.h"
#include "task.h"

#include "app.h"
#include "cfg_store.h"
#include "radar_settings.h"

#if defined(STILLPOINT_RADAR_SETTINGS_PLACEHOLDER) && !defined(STILLPOINT_BUILD_CHECK)
#error "radar_settings.h is the build-check placeholder: export the real one from Radar Fusion GUI"
#endif

int rf_radar_start(const rf_room_t *room, const rf_box_t *zones, int n_zones);

/* Main stack (start-up and interrupts): the SDK's default_stack_size for this
 * device (platform/Device/component/mgm260pb32vna.slcc), placed by the linker
 * script's .stack section. Tasks have their own stacks in the FreeRTOS heap. */
__attribute__((section(".stack"), used)) static uint64_t s_main_stack[4096 / 8];

int main(void)
{
    CHIP_Init();
    sl_device_init_dcdc();
    sl_device_init_emu();
    sl_clock_manager_runtime_init();
    sl_device_init_hfxo();
    sl_device_init_dpll();
    sl_clock_manager_init();

    sl_sleeptimer_init();
    DMADRV_Init();
    nvm3_initDefault();
    sl_iostream_eusart_init_instances();
    sl_iostream_set_system_default(sl_iostream_vcom_handle);
    sl_iostream_uart_set_read_block(sl_iostream_uart_vcom_handle, false);  /* rf_diag_poll */
    sl_spidrv_init_instances();

    rf_room_t room;
    rf_box_t zones[RF_APP_MAX_ZONES];
    int n_zones;
    rf_cfg_load(&room, zones, &n_zones);
    (void)rf_radar_start(&room, zones, n_zones);  /* on failure the task is absent and
                                                     nothing is published */
    vTaskStartScheduler();
    for (;;) {
    }
}
