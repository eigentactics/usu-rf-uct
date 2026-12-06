/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;

typedef const uint8_t *(*get_config_fn)(void);
typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t word_t __attribute__((__may_alias__));

uint32_t r_llm_adv_hdl_to_id(void *handle, void *out)
{
    const uintptr_t wanted = (uintptr_t)handle;
    uint32_t id = 0;
    uint32_t context = 0;

    for (;;) {
        get_config_fn get_config = (get_config_fn)r_plf_funcs_p[14];
        if (id >= get_config()[13])
            break;

        const uint8_t *env = (const uint8_t *)p_llm_env;
        void **platform = r_plf_funcs_p;
        uintptr_t base = *(const word_t *)(env + 8);
        const uint8_t *entry = (const uint8_t *)(base + 68u * id);
        uint32_t state = entry[64];

        if (state >= 1u && state <= 3u) {
            context = *(const word_t *)entry;
            if (context == 0)
                ((assert_fn)platform[3])(id, state, "llm_adv.c", 3360u);

            if (*(const uint8_t *)(uintptr_t)context == wanted)
                break;
        }

        id = (uint8_t)(id + 1u);
    }

    get_config_fn get_config = (get_config_fn)r_plf_funcs_p[14];
    if (id >= get_config()[13])
        return 255u;

    if (out != 0)
        *(word_t *)out = context;

    return id;
}
