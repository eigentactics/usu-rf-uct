/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t word32_alias __attribute__((__may_alias__));

uint32_t r_lld_update_con_offset(void)
{
    for (uint32_t i = 0; ; ++i) {
        const uint8_t *config =
            ((const uint8_t *(*)(void))r_plf_funcs_p[56 / 4])();

        if (i >= config[13])
            return (uint32_t)(uintptr_t)config;

        if (*(const word32_alias *)(lld_con_env + 4 * i) == 0)
            continue;

        uint32_t id = (uint8_t)i;
        uint8_t *entry =
            ((uint8_t *(*)(uint32_t))r_ip_funcs_p[1264 / 4])(id);

        if (entry != 0) {
            uint32_t offset =
                ((uint32_t (*)(uint32_t))r_ip_funcs_p[884 / 4])(id);
            *(word32_alias *)(entry + 8) = offset;
        }
    }
}
