/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_init_tx_descriptor_old(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

extern uint32_t rw_ble_write_buf(uint32_t, uint32_t, uint32_t);

uint32_t rw_ble_adv_txptr_init(uint32_t p0, uint32_t p1,
                              uint32_t p2, uint32_t p3,
                              uint32_t p4, uint32_t p5)
{
    const uint32_t desc0 = UINT32_C(0x3fcd0300);
    const uint32_t desc1 = UINT32_C(0x3fcd0320);
    const uint32_t buf0 = UINT32_C(0x3fcd0340);
    const uint32_t buf1 = UINT32_C(0x3fcd0440);

    rw_le_v9_init_tx_descriptor_old(0, desc0, desc1, 0, 0, 0, 0, 0,
                                  p0, 1, 1, 20, buf0);
    rw_le_v9_init_tx_descriptor_old(0, desc1, desc0, 0, 0, 0, 0, 0,
                                  p1, 1, 1, 24, buf1);

    (void)rw_ble_write_buf(buf0, p2, p3);
    return rw_ble_write_buf(buf1, p4, p5);
}
