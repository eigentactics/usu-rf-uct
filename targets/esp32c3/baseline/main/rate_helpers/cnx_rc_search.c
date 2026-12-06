/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include "net80211/cnx.h"


/* Keep the comparison as an external call to memcmp. */
extern int rc_memcmp(const void *, const void *, size_t) __asm__("memcmp");

void *cnx_rc_search(const uint8_t *addr)
{
    const unsigned count = g_cnxMgr.rc_count;

    for (unsigned i = 0; i < count; ++i) {
        uint32_t entry_addr;
        __builtin_memcpy(&entry_addr, &g_cnxMgr.rc[i], sizeof entry_addr);
        if (entry_addr != 0) {
            uint8_t *entry = (uint8_t *)(uintptr_t)entry_addr;
            if (rc_memcmp(entry + 4, addr, 6) == 0)
                return entry;
        }
    }

    return NULL;
}
