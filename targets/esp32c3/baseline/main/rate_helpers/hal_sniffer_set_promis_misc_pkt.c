/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

void hal_sniffer_set_promis_misc_pkt(uint32_t enabled, uint32_t flags)
{
    volatile uint32_t *const reg_f4 =
        &WIFI_MAC_REG32(WIFI_MAC_SNIFFER_MISC0_REG);
    volatile uint32_t *const reg_f8 =
        &WIFI_MAC_REG32(WIFI_MAC_SNIFFER_MISC1_REG);
    const uint32_t field_mask = UINT32_C(0xffff00ff);
    uint32_t value = *reg_f4 & field_mask;

    if (enabled != 0) {
        *reg_f4 = value | UINT32_C(0x7800);
        value = *reg_f4;
        *reg_f4 = (value & UINT32_C(0xffffff00)) | UINT32_C(0xf8);

        value = *reg_f8;
        *reg_f8 = (value & field_mask) | UINT32_C(0x4000);
        value = *reg_f8;
        *reg_f8 = value | UINT32_C(0xff);

        if ((flags & UINT32_C(0x40)) != 0) {
            value = *reg_f4;
            *reg_f4 = (value & field_mask) | UINT32_C(0x4100);
        }
    } else {
        *reg_f4 = value;
        value = *reg_f4;
        *reg_f4 = value | UINT32_C(0xff);

        value = *reg_f8;
        *reg_f8 = value & field_mask;
        value = *reg_f8;
        *reg_f8 = value | UINT32_C(0xff);
    }
}
