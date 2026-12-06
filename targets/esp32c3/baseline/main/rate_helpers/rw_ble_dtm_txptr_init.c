/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_le_v9_init_tx_descriptor_old(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t);

uint32_t rw_ble_dtm_txptr_init(uint32_t first, uint32_t second,
                               uint32_t common)
{
    (void)rw_le_v9_init_tx_descriptor_old(
        0, 0x3fcd0300u, 0x3fcd0320u, 0, 0, 0, 0, 0,
        first, 1, 1, common, 0x3fcd0340u);

    return rw_le_v9_init_tx_descriptor_old(
        0, 0x3fcd0320u, 0x3fcd0300u, 0, 0, 0, 0, 0,
        second, 1, 1, common, 0x3fcd0440u);
}
