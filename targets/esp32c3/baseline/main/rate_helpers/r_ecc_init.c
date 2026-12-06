/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ecc_env[];
extern void **r_modules_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*register_handler_fn)(uint32_t, void *);
typedef void (*clear_event_fn)(uint32_t);
typedef uint32_t (*init_list_fn)(void *);
typedef void *(*pop_front_fn)(void *);
typedef void (*release_fn)(void *);

uint32_t r_ecc_init(uint32_t mode)
{
    switch (mode) {
    case 0: {
        void **table = r_modules_funcs_p;
        register_handler_fn register_handler = (register_handler_fn)table[64];
        void *handler = table[224];
        return register_handler(1, handler);
    }

    case 2:
        ((clear_event_fn)r_modules_funcs_p[59])(1);

        for (;;) {
            uint32_t head = *(const alias_u32 *)(const void *)ecc_env;
            void **table = r_modules_funcs_p;
            if (head == 0)
                break;

            void *node = ((pop_front_fn)table[16])(ecc_env);
            uint32_t nested = *(const alias_u32 *)((uintptr_t)node + 328u);

            if (nested != 0)
                ((release_fn)r_modules_funcs_p[68])((void *)(uintptr_t)nested);

            ((release_fn)r_modules_funcs_p[68])(node);
        }
        /* Fall through to initialize the empty list. */
    case 1:
        return ((init_list_fn)r_modules_funcs_p[11])(ecc_env);

    default:
        return mode;
    }
}
