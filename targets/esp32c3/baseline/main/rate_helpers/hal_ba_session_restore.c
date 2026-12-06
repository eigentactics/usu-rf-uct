/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

#include "pp/hal_mac.h"

void hal_ba_session_restore(const uint32_t *first,
                            const uint32_t *second,
                            const uint32_t *third)
{
    for (size_t i = 0; i < WIFI_MAC_RX_BA_NUM; ++i) {
        uintptr_t base = WIFI_MAC_RX_BA_BASE - WIFI_MAC_RX_BA_STRIDE * i;
        volatile uint32_t *control = (volatile uint32_t *)base;

        if ((*control & WIFI_MAC_RX_BA_VALID) == 0)
            continue;

        uint32_t value = *control;
        *control = value & ~WIFI_MAC_RX_BA_VALID;

        volatile uint32_t *field = (volatile uint32_t *)(base + WIFI_MAC_RX_BA_SSN_OFF);
        value = *field;
        *field = (value & UINT32_C(0xfffff000)) |
                 (first[i] & UINT32_C(0x00000fff));

        *(volatile uint32_t *)(base + WIFI_MAC_RX_BA_BITMAP_LO_OFF) = second[i];
        *(volatile uint32_t *)(base + WIFI_MAC_RX_BA_BITMAP_HI_OFF) = third[i];

        value = *control;
        *control = value | WIFI_MAC_RX_BA_VALID;
    }
}
