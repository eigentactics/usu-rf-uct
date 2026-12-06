/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_sync_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef void (*prepare_fn)(uint8_t *, uint32_t);
typedef void (*notify_fn)(uint32_t);
typedef uint32_t (*finish_fn)(uint32_t, uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);

uint32_t r_lld_sync_frm_skip_isr(uint32_t index)
{
    uint32_t offset = index << 2;
    uint8_t *env = (uint8_t *)(uintptr_t)
        *(const env_word_t *)(const void *)(lld_sync_env + offset);

    if (env == 0)
        return ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_sync.c", 1164);

    ((prepare_fn)r_ip_funcs_p[1720 / 4])(env, 1);

    if (env[99] == 1) {
        ((notify_fn)r_ip_funcs_p[376 / 4])(index);
        env[99] = 0;
    }

    uint8_t state = env[91];
    void **ip = r_ip_funcs_p;
    uint32_t id = env[85];

    if (state == 2)
        return ((finish_fn)ip[316 / 4])(id, 0);

    return ((finish_fn)ip[364 / 4])(id, 1);
}
