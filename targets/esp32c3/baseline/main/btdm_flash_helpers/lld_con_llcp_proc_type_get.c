/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t llcp_anchor[] __asm__("w59_lld_con_LANCHOR1");

uint8_t lld_con_llcp_proc_type_get(uint32_t link_id)
{
    uint32_t offset = ((link_id + UINT32_C(24)) << 1) + UINT32_C(13);
    uintptr_t address = (uintptr_t)llcp_anchor + offset;

    return *(const uint8_t *)address;
}
