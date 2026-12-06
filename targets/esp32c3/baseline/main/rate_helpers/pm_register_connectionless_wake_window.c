/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void **g_osi_funcs_p;

/* These declarations model the a0 register at each RV32 call boundary. */
extern uint32_t pm_update_by_connectionless_status(uint32_t);
extern uint32_t pm_on_coex_schm_status_config(uint32_t);
extern uint32_t pm_coex_schm_process_restart(uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void *(*osi_alloc_fn)(uint32_t);
typedef uint32_t (*osi_status_fn)(uint32_t);

uint32_t pm_register_connectionless_wake_window(uint32_t window)
{
    if (window == 0)
        return 0;

    const volatile alias_u16 *key =
        (const volatile alias_u16 *)(uintptr_t)window;
    if (*key == 0)
        return window;

    osi_alloc_fn allocate = (osi_alloc_fn)g_osi_funcs_p[360 / 4];
    volatile alias_u32 *node = allocate(8);
    if (node == 0)
        return 0;

    uint32_t node_addr = (uint32_t)(uintptr_t)node;
    volatile alias_u32 *head_slot = (volatile alias_u32 *)(
        (uint8_t *)&g_pm + offsetof(struct pm, connectionless_windows));
    volatile alias_u32 head = *head_slot;

    node[0] = window;
    node[1] = 0;

    volatile alias_u32 *link = &head;
    for (;;) {
        uint32_t next_addr = *link;
        if (next_addr == 0)
            break;

        volatile alias_u32 *next =
            (volatile alias_u32 *)(uintptr_t)next_addr;
        uint32_t next_window = next[0];
        uint16_t next_key =
            *(const volatile alias_u16 *)(uintptr_t)next_window;
        uint16_t new_key = *key;

        if (next_key < new_key) {
            node[1] = next_addr;
            break;
        }
        link = &next[1];
    }

    *link = node_addr;
    *head_slot = head;

    uint32_t result = pm_update_by_connectionless_status(node_addr);
    if (*(const volatile uint8_t *)((const uint8_t *)&g_pm +
                                    offsetof(struct pm, started)) != 0)
        return result;

    result = pm_on_coex_schm_status_config(0);
    osi_status_fn status = (osi_status_fn)g_osi_funcs_p[400 / 4];
    result = status(result);
    if (result == 0)
        return 0;

    return pm_coex_schm_process_restart(result);
}
