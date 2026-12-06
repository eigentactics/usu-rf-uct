/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void *p_llm_env;

static uint8_t activity_limit(void)
{
    typedef const uint8_t *(*config_fn)(void);
    const volatile uint8_t *config = ((config_fn)r_plf_funcs_p[14])();
    return config[13];
}

static uint8_t activity_state(uint8_t id)
{
    const uint8_t *slot = (const uint8_t *)p_llm_env + 8;
    uint32_t base = (uint32_t)slot[0]
                  | ((uint32_t)slot[1] << 8)
                  | ((uint32_t)slot[2] << 16)
                  | ((uint32_t)slot[3] << 24);

    return ((const uint8_t *)(uintptr_t)base)[68u * id + 64u];
}

uint32_t llm_hdl_to_id(uint32_t type, uint32_t handle)
{
    uint8_t id = activity_limit();

    switch (type) {
    case 0: {
        typedef uint32_t (*lookup_fn)(uint32_t, uint32_t);
        if (((const uint8_t *)p_llm_env)[215] == 1)
            handle = 255;
        return ((lookup_fn)r_ip_funcs_p[337])(handle, 0);
    }

    case 1:
    case 2:
        for (id = 0; id < activity_limit(); ++id) {
            uint8_t state = activity_state(id);
            if (type == 1 ? (uint8_t)(state - 6) <= 2 : state == 5)
                break;
        }
        return id;

    case 3:
        id = (uint8_t)handle;
        if (id >= activity_limit() || activity_state(id) == 9)
            return id;
        return activity_limit();

    case 4:
        return (uint8_t)handle;

    default:
        return id;
    }
}
