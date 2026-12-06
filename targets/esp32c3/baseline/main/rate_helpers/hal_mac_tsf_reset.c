/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

extern void wDev_reset_bcnSendTick(void);

void hal_mac_tsf_reset(uint32_t interface_id)
{
    volatile uint32_t *const control = &WIFI_MAC_REG32(WIFI_TSF_CTRL_REG);
    volatile uint32_t *const load_low = &WIFI_MAC_REG32(WIFI_TSF_LOAD_LO_REG);
    volatile uint32_t *const load_high = &WIFI_MAC_REG32(WIFI_TSF_LOAD_HI_REG);
    volatile uint32_t *const station = &WIFI_MAC_REG32(WIFI_TSF_CFG_REG(0));
    volatile uint32_t *const softap = &WIFI_MAC_REG32(WIFI_TSF_CFG_REG(1));

    if (interface_id == 0u) {
        *softap &= 0x3fffffffu;
        wDev_reset_bcnSendTick();
        *load_low = 0u;
        *load_high = 0u;
        *control |= WIFI_TSF_CTRL_LOAD(1);
        *softap |= 0xc0000000u;
    } else if (interface_id == 1u) {
        *station &= ~WIFI_TSF_CFG_ENABLE;
        *load_low = 0u;
        *load_high = 0u;
        *control |= WIFI_TSF_CTRL_LOAD(0);
        *station |= WIFI_TSF_CFG_ENABLE;

        *softap &= ~WIFI_TSF_CFG_ENABLE;
        *load_low = 0u;
        *load_high = 0u;
        *control |= WIFI_TSF_CTRL_LOAD(1);
        *softap |= WIFI_TSF_CFG_ENABLE;
    }
}
