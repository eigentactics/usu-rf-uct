/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

/* void in esp_coexist_debug.h; retail passes on the a0 it leaves. */
extern uint32_t pm_update_by_connectionless_status(void);
extern void pm_on_coex_schm_status_config(uint32_t status);
extern int pm_coex_schm_process_restart(void);

uint32_t pm_unregister_connectionless_wake_window(const uint16_t *window)
{
    if (window == NULL)
        return 0;

    /* Retail unlinks through a stack copy of the list head (a sentinel whose
       next is the head) and writes the head back only after _free, also when
       nothing matched: while _free runs, g_pm still points at a removed head. */
    struct pm_connectionless_node head = { .next = g_pm.connectionless_windows };
    struct pm_connectionless_node *prev = &head;
    for (struct pm_connectionless_node *node; (node = prev->next) != NULL; prev = node) {
        if (node->window == window) {
            prev->next = node->next;
            g_osi_funcs_p->_free(node);
            break;
        }
    }
    g_pm.connectionless_windows = head.next;

    uint32_t result = pm_update_by_connectionless_status();
    if (g_pm.started)
        return result;
    pm_on_coex_schm_status_config(0);
    if (g_osi_funcs_p->_coex_status_get() == 0)
        return 0;
    return pm_coex_schm_process_restart();
}
