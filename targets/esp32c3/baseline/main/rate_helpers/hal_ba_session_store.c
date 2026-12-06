/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

#include "pp/hal_mac.h"

void hal_ba_session_store(uint32_t *first, uint32_t *second, uint32_t *third)
{
    uintptr_t reg = WIFI_MAC_RX_BA_BASE;

    for (size_t i = 0; i < WIFI_MAC_RX_BA_NUM; ++i, reg -= WIFI_MAC_RX_BA_STRIDE) {
        uint32_t status = *(volatile uint32_t *)reg;

        if ((status & WIFI_MAC_RX_BA_VALID) != 0) {
            uint32_t value = *(volatile uint32_t *)(reg + WIFI_MAC_RX_BA_SSN_OFF);
            ((volatile uint32_t *)first)[i] = value >> 20;

            value = *(volatile uint32_t *)(reg + 24);
            ((volatile uint32_t *)second)[i] = value;

            value = *(volatile uint32_t *)(reg + 28);
            ((volatile uint32_t *)third)[i] = value;
        }
    }
}
