/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_cntl_pkt_info[84];

uint32_t r_lld_con_cntl_pkt_info_get(void)
{
    return (uint32_t)(uintptr_t)lld_con_cntl_pkt_info;
}
