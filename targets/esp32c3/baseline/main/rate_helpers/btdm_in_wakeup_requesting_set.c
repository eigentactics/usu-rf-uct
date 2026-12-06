/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern void *g_waking_sleeping_sem;

uint32_t btdm_in_wakeup_requesting_set(uint32_t requesting)
{
    void **osi = r_osi_funcs_p;
    void *sem = g_waking_sleeping_sem;

    if (requesting != 0) {
        typedef uint32_t (*take_fn)(void *, uint32_t);
        return ((take_fn)osi[13])(sem, UINT32_MAX);
    }

    typedef void (*give_fn)(void *);
    ((give_fn)osi[14])(sem);

    typedef uint32_t (*platform_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    return ((platform_fn)r_plf_funcs_p[10])(6, 0, 0, 0);
}
