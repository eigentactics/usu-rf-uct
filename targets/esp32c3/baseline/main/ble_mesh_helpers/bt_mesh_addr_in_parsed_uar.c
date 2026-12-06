/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t bt_mesh_addr_in_parsed_uar(uint32_t start, uint32_t offset,
                                    uint32_t addr)
{
    if (addr < start)
        return 0;

    uint32_t end = start + offset;

    /* Flip the sign bits to reproduce RV32's signed comparison. */
    return (end ^ UINT32_C(0x80000000)) >=
           (addr ^ UINT32_C(0x80000000));
}
