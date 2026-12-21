/* PLACEHOLDER for the build check only. NOT a radar configuration.
 *
 * The real radar_settings.h is exported from Infineon Radar Fusion GUI (port
 * README, step 5). This file only carries the frame dimensions and the band of
 * RF_RADAR_CFG_V1, so that radar_settings_check.h and radar_port.c build. The
 * register list is all zeros: firmware built with it must never be flashed.
 * main.c refuses to build with it unless STILLPOINT_BUILD_CHECK is defined. */
#pragma once
#include <stdint.h>

#define STILLPOINT_RADAR_SETTINGS_PLACEHOLDER 1

#define XENSIV_BGT60TRXX_CONF_START_FREQ_HZ (60000000000ULL)
#define XENSIV_BGT60TRXX_CONF_END_FREQ_HZ (61250000000ULL)
#define XENSIV_BGT60TRXX_CONF_NUM_SAMPLES_PER_CHIRP (128)
#define XENSIV_BGT60TRXX_CONF_NUM_CHIRPS_PER_FRAME (32)
#define XENSIV_BGT60TRXX_CONF_NUM_RX_ANTENNAS (3)
#define XENSIV_BGT60TRXX_CONF_NUM_TX_ANTENNAS (1)

/* One word per BGT60TR13C register address (0x00-0x5F); a Radar Fusion export
 * lists only the registers it sets, so the real table is no larger. */
#define XENSIV_BGT60TRXX_CONF_NUM_REGS (96)
static const uint32_t register_list[XENSIV_BGT60TRXX_CONF_NUM_REGS] = {0};
