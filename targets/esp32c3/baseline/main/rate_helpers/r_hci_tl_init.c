/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t hci_tl_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void (*list_init_fn)(void *);
typedef uint32_t (*event_register_fn)(uint32_t, void *);

uint32_t r_hci_tl_init(uint32_t init_type)
{
    uint32_t result = init_type;

    if (init_type == 0) {
        /* Keep the external memset call even when built with optimization. */
        void *(*volatile clear_env)(void *, int, size_t) = memset;
        clear_env(hci_tl_env, 0, 40);

        ((list_init_fn)r_modules_funcs_p[11])(hci_tl_env);
        ((list_init_fn)r_modules_funcs_p[11])(hci_tl_env + 8);

        hci_tl_env[20] = 1;

        ((event_register_fn)r_modules_funcs_p[64])(6, r_ip_funcs_p[14]);
        ((event_register_fn)r_modules_funcs_p[64])(7, r_ip_funcs_p[15]);
        result = ((event_register_fn)r_modules_funcs_p[64])(5, r_ip_funcs_p[20]);
    }

    hci_tl_env[21] = 5;
    return result;
}
