/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_plf_funcs_p;

typedef const uint8_t *(*platform_config_get_fn)(void);
typedef uint32_t env_word_t __attribute__((__may_alias__));

uint32_t r_lld_con_count_get(void)
{
    const uint8_t *slot = lld_con_env;
    uint32_t index = 0;
    uint8_t count = 0;

    for (;;) {
        platform_config_get_fn get_config =
            (platform_config_get_fn)r_plf_funcs_p[14];
        const uint8_t *config = get_config();

        if (index >= config[13])
            return count;

        if (*(const env_word_t *)(const void *)slot != 0)
            ++count;

        ++index;
        slot += 4;
    }
}
