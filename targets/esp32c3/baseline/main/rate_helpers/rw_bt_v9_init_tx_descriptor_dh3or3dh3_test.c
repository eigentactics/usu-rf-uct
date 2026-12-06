/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_init_tx_descriptor(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t rw_bt_v9_init_tx_descriptor_dh3or3dh3_test(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    return rw_init_tx_descriptor(arg0, arg1, 0u, 0u, 1u, 11u, 2u, 500u,
                                 1u, 2u, arg2, arg3);
}
