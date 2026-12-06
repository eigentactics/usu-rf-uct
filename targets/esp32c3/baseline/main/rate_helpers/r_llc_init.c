/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t TASK_DESC_LLC[];
extern uint8_t llc_env[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static void clear_state(void *state)
{
    volatile alias_u16 *fields = state;
    fields[0] = 0;
    fields[1] = 0;
}

uint32_t r_llc_init(void *arg)
{
    uintptr_t mode = (uintptr_t)arg;
    typedef void *(*get_state_fn)(void *);
    void *state = ((get_state_fn)r_ip_funcs_p[580])(arg);

    switch (mode) {
    case 0: {
        typedef uint32_t (*register_task_fn)(uint32_t, const void *);
        return ((register_task_fn)r_modules_funcs_p[89])(1, TASK_DESC_LLC);
    }

    case 1: {
        void *(*volatile clear_env)(void *, int, size_t) = memset;
        void *result = clear_env(llc_env, 0, 40);
        clear_state(state);
        return (uint32_t)(uintptr_t)result;
    }

    case 2: {
        typedef const uint8_t *(*get_config_fn)(void *);
        typedef uint32_t (*reset_link_fn)(uint32_t, uint32_t);

        void **plf = r_plf_funcs_p;
        clear_state(state);
        const uint8_t *config = ((get_config_fn)plf[14])(state);
        uint32_t result = (uint32_t)(uintptr_t)config;
        uint8_t start = (uint8_t)(config[13] - 1);

        if (start < 128) {
            for (int i = start; i >= 0; --i) {
                const volatile alias_u32 *entry =
                    (const volatile alias_u32 *)(llc_env + 4 * i);
                result = (uint32_t)i;
                if (*entry != 0)
                    result = ((reset_link_fn)r_ip_funcs_p[407])(result, 1);
            }
        }
        return result;
    }

    default:
        return (uint32_t)(uintptr_t)state;
    }
}
