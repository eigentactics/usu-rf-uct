/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef void (*osi_hook_t)(void);
typedef void (*assert_hook_t)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t env_word_t __attribute__((__may_alias__));

uint32_t r_lld_con_rssi_get(uint32_t link_id)
{
    uint32_t result;

    ((osi_hook_t)r_osi_funcs_p[5])();

    const uint32_t offset = link_id << 2;
    const uintptr_t env = *(const env_word_t *)(lld_con_env + offset);

    if (env != 0) {
        result = (uint32_t)(int32_t)*(const int8_t *)(env + 149u);
    } else {
        /* The original .LC0 string is not supplied. */
        ((assert_hook_t)r_plf_funcs_p[3])(link_id, 0, "lld_con.c", 0x1255u);
        result = 0;
    }

    ((osi_hook_t)r_osi_funcs_p[6])();
    return result;
}
