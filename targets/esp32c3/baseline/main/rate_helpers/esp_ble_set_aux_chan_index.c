/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t lld_ch_idx_set(uint32_t a0);

uint32_t esp_ble_set_aux_chan_index(uint32_t a0)
{
    return lld_ch_idx_set(a0);
}
