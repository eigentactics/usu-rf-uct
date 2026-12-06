/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "scan_queue_abi.h"

extern void free_bss_info(void *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void clear_bss_queue(void)
{
    wifi_log(1u, 8u, 4u, "clear scan ap list");
    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

    uint8_t *const head_slot = g_ic + QUEUE_HEAD_OFFSET;
    const uint8_t *entry;

    while ((entry = load_pointer(head_slot)) != NULL) {
        const uint8_t *next = load_pointer(entry);
        memcpy(head_slot, &next, sizeof next);

        if (next == NULL) {
            memcpy(head_slot + sizeof next, &head_slot, sizeof head_slot);
        }

        free_bss_info((void *)entry);
    }

    scannum = 0;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
}
