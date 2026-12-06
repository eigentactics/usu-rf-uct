/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;

typedef void (*two_arg_fn)(uint32_t, uint32_t);
typedef void (*three_arg_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef unsigned char *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(void *);
typedef void (*no_arg_fn)(void);

static uint32_t load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static unsigned char *activity_at(const unsigned char *env, uint32_t offset)
{
    const unsigned char *p = env + 8;
    uint32_t base = (uint32_t)p[0] | ((uint32_t)p[1] << 8)
                  | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);

    return (unsigned char *)(uintptr_t)(base + offset);
}

uint32_t f_lld_scan_end_ind_handler_hack(uint32_t msg_id, uint32_t param)
{
    (void)msg_id;

    uint32_t act_id = ((const unsigned char *)(uintptr_t)param)[1];
    uint32_t offset = act_id * 68u;
    unsigned char *env = p_llm_env;
    unsigned char *activity = activity_at(env, offset);
    uint32_t mode = env[215];
    uint32_t state = activity[64];

    if (state == 8u) {
        ((two_arg_fn)r_ip_funcs_p[1208 / 4])(
            mode == 1u ? 0x200cu : 0x2042u, 0u);
        activity_at(p_llm_env, offset)[64] = 6u;
    } else if (mode == 1u) {
        ((assert_fn)r_plf_funcs_p[8 / 4])(0u, "llm_scan.c", 0x87bu);
    } else {
        uint32_t period = load_le16(activity + 42);
        void **modules = r_modules_funcs_p;

        if (period != 0u) {
            uint32_t delay = (period << 7) - load_le16(activity + 40);
            ((three_arg_fn)modules[196 / 4])(3u, 0u, delay);
        } else {
            unsigned char *event =
                ((alloc_fn)modules[200 / 4])(0x1104u, 0u, 62u, 1u);
            event[0] = 17u;
            ((send_fn)r_ip_funcs_p[140 / 4])(event);
            activity_at(p_llm_env, offset)[64] = 6u;
        }

        void **hooks = bt_rf_coex_hooks_p;
        if (hooks != 0 && hooks[0] != 0)
            ((three_arg_fn)hooks[0])(act_id, 3u, 0u);
    }

    env = p_llm_env;
    state = activity_at(env, offset)[64];
    if (state == 6u || (env[212] & 2u) != 0u) {
        volatile unsigned char *flags = env;
        flags[210] = 0u;
        flags[209] = 0u;
        if (state == 6u)
            ((no_arg_fn)r_ip_funcs_p[1340 / 4])();
    }

    return 0u;
}
