/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t lld_le_pkt_env[12];

uint32_t lld_le_pkt_err_clear(uint32_t index)
{
    lld_le_pkt_env[index & UINT32_C(0x3fffffff)] = 0;
    return 0;
}
