/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern uint8_t ke_env[];

uint32_t r_ke_msg_send(uint32_t param)
{
    typedef void (*osi_hook_t)(void);
    typedef void (*queue_push_t)(void *, void *);
    typedef uint32_t (*event_set_t)(uint32_t);

    ((osi_hook_t)r_osi_funcs_p[5])();

    ((queue_push_t)r_modules_funcs_p[17])(
        ke_env, (void *)((uintptr_t)param - 12u));

    ((osi_hook_t)r_osi_funcs_p[6])();

    return ((event_set_t)r_modules_funcs_p[66])(3u);
}
