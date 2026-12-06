/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t s_route_entries[];
extern void route_timeout_handler(void *arg);
extern void sys_untimeout(void (*handler)(void *), void *arg);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t route_table_remove_all_routes(void)
{
    enum { ENTRY_SIZE = 56, TABLE_SIZE = 560 };

    for (unsigned offset = 0; offset < TABLE_SIZE; offset += ENTRY_SIZE) {
        uint8_t *entry = s_route_entries + offset;

        if (load_le32(entry + 52) != 0 &&
            load_le32(entry + 48) != UINT32_MAX) {
            sys_untimeout(route_timeout_handler, entry);
        }
    }

    memset(s_route_entries, 0, TABLE_SIZE);
    return 0;
}
