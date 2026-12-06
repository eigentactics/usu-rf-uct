/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*get_config_fn)(void);
typedef void (*release_set_fn)(uint8_t);

static uintptr_t load_le32(const unsigned char *p)
{
    return (uintptr_t)p[0]
         | ((uintptr_t)p[1] << 8)
         | ((uintptr_t)p[2] << 16)
         | ((uintptr_t)p[3] << 24);
}

uint32_t r_llm_adv_set_all_release(void)
{
    for (uint32_t i = 0; ; ++i) {
        const unsigned char *config =
            ((get_config_fn)r_plf_funcs_p[56 / 4])();

        if (i >= config[13])
            return (uint32_t)(uintptr_t)config;

        const unsigned char *env = p_llm_env;
        const unsigned char *sets =
            (const unsigned char *)load_le32(env + 8);
        unsigned int state = sets[68u * i + 64u];

        if ((state >= 1u && state <= 3u) ||
            (state >= 10u && state <= 13u)) {
            ((release_set_fn)r_ip_funcs_p[1360 / 4])((uint8_t)i);
        }
    }
}
