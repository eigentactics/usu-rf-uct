/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void _mesh_roots_process_yield(uint32_t, uint32_t, uint32_t);
extern void _mesh_roots_process_gone(uint32_t, uint32_t, uint32_t);
extern void _mesh_roots_process_conflict_table(uint32_t);

static uint16_t load_ttl(const volatile uint8_t *p)
{
    uint32_t hi = p[1];
    uint32_t lo = p[0];
    return (uint16_t)((hi << 8) | lo);
}

uint32_t mesh_process_roots_ie_ttl(uint32_t mode, uint32_t ttl_addr,
                                  uint32_t arg2)
{
    if (mode > 3u || ttl_addr == 0u || arg2 == 0u)
        return UINT32_MAX;

    if (mode == 1u)
        return 0u;

    volatile uint8_t *ttl = (volatile uint8_t *)(uintptr_t)ttl_addr;

    if ((mode == 2u || mode == 3u) && load_ttl(ttl) == 1u) {
        _mesh_roots_process_yield(mode, mode == 2u ? 0x10a5u : 0x10afu,
                                  arg2);
        if (mode == 2u)
            _mesh_roots_process_gone(2u, 0u, 0u);
        _mesh_roots_process_conflict_table(mode);
    }

    uint16_t next = (uint16_t)(load_ttl(ttl) - 1u);
    ttl[0] = (uint8_t)next;
    ttl[1] = (uint8_t)(next >> 8);
    return 0u;
}
