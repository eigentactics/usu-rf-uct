/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_set_tx_pti(uint32_t index, uint32_t first, uint32_t second,
                    uint32_t third, uint32_t fourth, uint32_t fifth,
                    uint32_t sixth)
{
    volatile uint32_t *reg = &WIFI_MAC_REG32(WIFI_MAC_TXQ_CONF_REG(index));
    uint32_t value = *reg;

    *reg = (value & UINT32_C(0x0fffffff)) | (first << 28);

    reg = (volatile uint32_t *)(uintptr_t)
        (UINT32_C(0x600342fc) - index * UINT32_C(76));

    value = *reg;
    *reg = (value & UINT32_C(0xffff0fff)) |
           ((second << 12) & UINT32_C(0x0000f000));

    value = *reg;
    *reg = (value & UINT32_C(0xfffff0ff)) |
           ((third << 8) & UINT32_C(0x00000f00));

    value = *reg;
    *reg = (value & UINT32_C(0xffffff0f)) |
           ((fourth << 4) & UINT32_C(0x000000f0));

    value = *reg;
    *reg = (value & UINT32_C(0xfff0ffff)) |
           ((fifth << 16) & UINT32_C(0x000f0000));

    value = *reg;
    *reg = (value & UINT32_C(0x000fffff)) | (sixth << 20);
}
