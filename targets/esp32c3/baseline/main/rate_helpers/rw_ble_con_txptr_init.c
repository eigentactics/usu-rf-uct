/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_init_tx_descriptor_old(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t);

extern uint32_t rw_ble_write_buf(uint32_t, uint32_t, uint32_t);

uint32_t rw_ble_con_txptr_init(uint32_t config, uint32_t src0,
                              uint32_t len0, uint32_t src1,
                              uint32_t len1)
{
    const uint32_t desc0 = 0x3fcd0300u;
    const uint32_t desc1 = 0x3fcd0320u;
    const uint32_t buf0 = 0x3fcd0340u;
    const uint32_t buf1 = 0x3fcd0440u;

    rw_le_v9_init_tx_descriptor_old(1, desc0, desc1, 1, 0, 0, 1,
                                    config, 0, 1, 1, 20, buf0);
    rw_le_v9_init_tx_descriptor_old(1, desc1, desc0, 1, 0, 0, 1,
                                    config, 0, 1, 1, 24, buf1);

    (void)rw_ble_write_buf(buf0, src0, len0);
    return rw_ble_write_buf(buf1, src1, len1);
}
