/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t lld_enable_fixed_ch_idx(uint32_t a0);

uint32_t esp_ble_enable_fixed_aux_chan_index(uint32_t a0)
{
    return lld_enable_fixed_ch_idx(a0);
}
