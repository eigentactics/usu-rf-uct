/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char ke_env[];
extern uint32_t r_ble_log_internal_x2(uint32_t, void *, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_ke_mem_init(uint32_t type, void *memory, uint32_t size)
{
    const uint32_t base = (uint32_t)(uintptr_t)memory;
    const uint32_t start = (base + 3u) & ~UINT32_C(3);
    const uint32_t end = (base + size) & ~UINT32_C(3);
    const uintptr_t env = (uintptr_t)ke_env;

    *(volatile alias_u32 *)(env + 24u + 4u * type) = start;
    *(volatile alias_u16 *)(uintptr_t)(start + 2u) = (uint16_t)(end - start);
    *(volatile alias_u16 *)(uintptr_t)start = UINT16_C(0xA55A);
    *(volatile alias_u32 *)(uintptr_t)(start + 4u) = 0;
    *(volatile alias_u32 *)(uintptr_t)(start + 8u) = 0;
    *(volatile alias_u16 *)(env + 40u + 2u * type) = (uint16_t)size;

    return r_ble_log_internal_x2(UINT32_C(0x402A0233), memory,
                                 size | (type << 16));
}
