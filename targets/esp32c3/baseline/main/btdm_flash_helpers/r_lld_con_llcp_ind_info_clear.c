/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char lld_con_anchor1[] __asm__("w59_lld_con_LANCHOR1");

uint32_t r_lld_con_llcp_ind_info_clear(uint32_t link_id)
{
    uint32_t offset = (link_id + UINT32_C(24)) << 1;
    uintptr_t address = (uintptr_t)lld_con_anchor1 + offset + UINT32_C(12);

    *(volatile uint16_t *)address = 0;
    return offset;
}
