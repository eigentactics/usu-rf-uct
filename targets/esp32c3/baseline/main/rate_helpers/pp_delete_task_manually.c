/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void *pp_task_hdl;
extern void *s_wifi_queue;

typedef void (*delete_fn)(void *);

uint32_t pp_delete_task_manually(void)
{
    void *task = pp_task_hdl;
    if (task != 0) {
        ((delete_fn)g_osi_funcs_p[38])(task);
        pp_task_hdl = 0;
    }

    void *queue = s_wifi_queue;
    if (queue != 0) {
        ((delete_fn)g_osi_funcs_p[95])(queue);
        s_wifi_queue = 0;
    }

    return 0;
}
