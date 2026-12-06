/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ant_wifirx_cfg(uint32_t, uint32_t, uint32_t);
extern uint32_t ant_btrx_cfg(uint32_t, uint32_t, uint32_t);

/* The RV32 calling sequence takes three arguments in a0, a1, and a2. */
uint32_t ant_rx_cfg(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    ant_wifirx_cfg(arg0, arg1, arg2);
    return ant_btrx_cfg(arg0, arg1, arg2);
}
