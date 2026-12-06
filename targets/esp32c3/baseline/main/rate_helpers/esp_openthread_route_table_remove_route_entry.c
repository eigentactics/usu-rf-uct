/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_route_entries[];
extern void route_timeout_handler(void *);
extern void sys_untimeout(void (*handler)(void *), void *arg);

uint32_t esp_openthread_route_table_remove_route_entry(uint32_t entry)
{
    const uintptr_t addr = (uintptr_t)entry;
    const uintptr_t base = (uintptr_t)s_route_entries;

    if (addr < base || addr > base + 0x230u) {
        return 258u;
    }

    if (*(volatile const uint32_t *)(addr + 48u) != UINT32_MAX) {
        sys_untimeout(route_timeout_handler, (void *)addr);
    }

    *(volatile uint32_t *)(addr + 52u) = 0u;
    return 0u;
}
