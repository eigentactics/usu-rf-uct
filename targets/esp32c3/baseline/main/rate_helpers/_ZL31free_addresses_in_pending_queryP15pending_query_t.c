/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/* The original tail-calls free, leaving free's RV32 a0 value as the result. */
extern uint32_t free_with_a0_result(void *) __asm__("free");

uint32_t _ZL31free_addresses_in_pending_queryP15pending_query_t(uint32_t query)
{
    const unsigned char *base = (const unsigned char *)(uintptr_t)query;
    uint32_t kind;
    uint32_t address;

    memcpy(&kind, base + 1000, sizeof kind);
    memcpy(&address, base + (kind == 2u ? 964u : 972u), sizeof address);

    if (address == 0u)
        return 0u;

    return free_with_a0_result((void *)(uintptr_t)address);
}
