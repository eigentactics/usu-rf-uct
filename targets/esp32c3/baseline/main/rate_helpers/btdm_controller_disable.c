/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t g_rw_init_sem[];

typedef void (*post_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*sem_take_fn)(void *, uint32_t);
typedef void *sem_handle __attribute__((__may_alias__));

uint32_t btdm_controller_disable(void)
{
    ((post_fn)r_plf_funcs_p[10])(10u, 0u, 0u, 1u);

    sem_take_fn take = (sem_take_fn)r_osi_funcs_p[13];
    sem_handle sem = *(const sem_handle *)(const void *)g_rw_init_sem;
    return take(sem, UINT32_MAX);
}
