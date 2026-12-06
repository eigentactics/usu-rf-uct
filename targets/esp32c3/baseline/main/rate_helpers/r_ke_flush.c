/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_modules_funcs_p;

typedef void *(*pop_fn)(void *);
typedef void (*release_fn)(void *);

static void drain_queue(void *queue, unsigned release_slot)
{
    for (;;) {
        void *entry = ((pop_fn)r_modules_funcs_p[16])(queue);
        if (entry == 0)
            return;

        ((release_fn)r_modules_funcs_p[release_slot])(entry);
    }
}

uint32_t r_ke_flush(void)
{
    drain_queue(ke_env, 54);
    drain_queue(ke_env + 8, 54);
    drain_queue(ke_env + 16, 68);
    return 0;
}
