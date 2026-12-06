/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_le_v9_get_rxdone(uint32_t, uint32_t, uint32_t);

uint32_t rw_ble_pq_get_ScanA(uint32_t status_addr, uint32_t src_addr,
                             uint32_t dst_addr)
{
    uint32_t status;
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r"(status)
                      : "r"(status_addr)
                      : "memory");

    uint32_t result = rw_le_v9_get_rxdone(status_addr, src_addr, dst_addr);

    if (result != 0 && (status & UINT32_C(0x00010000)) == 0) {
        uint32_t low, high;
        __asm__ volatile (
            "lw  %0, 0(%2)\n\t"
            "lhu %1, 4(%2)\n\t"
            "sw  %0, 0(%3)\n\t"
            "sw  %1, 4(%3)"
            : "=&r"(low), "=&r"(high)
            : "r"(src_addr), "r"(dst_addr)
            : "memory");
    }

    return result;
}
