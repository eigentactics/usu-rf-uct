/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_ba_session_restore_by_hw_index(uint32_t hw_index,
                                        const uint32_t *seq,
                                        const uint32_t *state_lo,
                                        const uint32_t *state_hi)
{
    const uint32_t offset = hw_index * WIFI_MAC_RX_BA_STRIDE;
    const uint32_t enable_bit = WIFI_MAC_RX_BA_VALID;
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_CTRL_OFF) - offset);

    uint32_t value = *control;
    if ((value & enable_bit) == 0)
        return;

    value = *control;
    *control = value & ~enable_bit;

    value = state_lo[hw_index];
    *(volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_BITMAP_LO_OFF) - offset) = value;

    value = state_hi[hw_index];
    *(volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_BITMAP_HI_OFF) - offset) = value;

    const uint32_t seq_value = seq[hw_index];
    volatile uint32_t *const seq_reg =
        (volatile uint32_t *)(uintptr_t)((WIFI_MAC_RX_BA_BASE + WIFI_MAC_RX_BA_SSN_OFF) - offset);
    value = *seq_reg;
    *seq_reg = (value & UINT32_C(0xfffff000)) |
               (seq_value & UINT32_C(0x00000fff));

    value = *control;
    *control = value | enable_bit;
}
