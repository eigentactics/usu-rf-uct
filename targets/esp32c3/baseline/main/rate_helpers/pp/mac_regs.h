/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * ESP32-C3 Wi-Fi MAC registers read by the libpp.a reconstructions.
 *
 * ESP-IDF v6.1.1 components/soc/esp32c3 has no register definitions for the
 * Wi-Fi MAC, so these names are ours; each notes its evidence.
 */
#ifndef PP_MAC_REGS_H
#define PP_MAC_REGS_H

#include <stdint.h>

/*
 * Free-running 32-bit MAC clock in microseconds. Retail
 * esp_wifi_internal_get_mac_clock_time() and hal_now() return a load of this
 * word; esp_private/wifi.h documents that function as "the time information
 * from the MAC clock ... unit: microsecond".
 */
#define WIFI_MAC_CLOCK_REG 0x60035000u

/* hal_random() returns a load of this word. */
#define WIFI_MAC_RANDOM_REG 0x6003507cu

/* Queue-block control: the sleep/off-channel paths set bits 17-19 before
   handing the MAC to coexistence. */
#define WIFI_MAC_TXQ_BLOCK_REG 0x60033ca0u
#define WIFI_MAC_TXQ_BLOCK_SLEEP_MASK 0x000e0000u

/* Coexistence/PTI controls used by hal_coex.o. */
#define WIFI_MAC_COEX_RX_PTI_REG             0x600332acu
#define WIFI_MAC_COEX_RX_BEACON_TIME_REG     0x60035080u
#define WIFI_MAC_COEX_CONTROL_REG            0x60035084u
#define WIFI_MAC_COEX_RX_BEACON_CLEAR_REG    0x60035088u
#define WIFI_MAC_COEX_RX_BEACON_TIME_HI_REG  0x6003508cu
#define WIFI_MAC_COEX_RX_BEACON_CTRL_REG     0x60035090u
#define WIFI_MAC_COEX_RX_BEACON_PTI_REG      0x60035094u

/* Promiscuous/sniffer controls used by hal_sniffer.o. */
#define WIFI_MAC_SNIFFER_FILTER_REG          0x600330e4u
#define WIFI_MAC_SNIFFER_MISC0_REG           0x600330f4u
#define WIFI_MAC_SNIFFER_MISC1_REG           0x600330f8u
#define WIFI_MAC_SNIFFER_MASK_SET_REG        0x60033100u
#define WIFI_MAC_SNIFFER_MASK_CLEAR_REG      0x60033104u
#define WIFI_MAC_SNIFFER_MASK_CTRL_REG       0x6003310cu
#define WIFI_MAC_SNIFFER_STATS_REG           0x60033d48u

/* Power-management interrupt registers used by hal_pwr.o. */
#define WIFI_MAC_PWR_INTR_RAW_REG             0x60035114u
#define WIFI_MAC_PWR_INTR_STATUS_REG          0x60035118u
#define WIFI_MAC_PWR_INTR_CLEAR_REG           0x6003511cu

#define WIFI_MAC_REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

#endif
