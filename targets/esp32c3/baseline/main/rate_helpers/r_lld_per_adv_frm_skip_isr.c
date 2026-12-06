/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_per_adv_env[];
extern uint8_t rwip_priority[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef uint32_t (*assert_fn_t)(uint32_t, const char *, uint32_t);
typedef void (*remove_fn_t)(uint8_t *, uint32_t);
typedef uint8_t *(*alloc_fn_t)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn_t)(uint8_t *);
typedef uint32_t (*next_fn_t)(uint32_t);

uint32_t r_lld_per_adv_frm_skip_isr(uint32_t index)
{
    static const char source_file[] = "lld_per_adv.c";
    uintptr_t slot = (uintptr_t)lld_per_adv_env + (index << 2);
    uint8_t *env = (uint8_t *)(uintptr_t)*(const env_word_t *)slot;

    if (env == 0)
        return ((assert_fn_t)r_plf_funcs_p[8 / 4])(0, source_file, 1166);

    volatile uint8_t *fields = env;
    uint8_t state = fields[83];

    if (state != 1 && state != 2)
        ((assert_fn_t)r_plf_funcs_p[8 / 4])(0, source_file, 1138);

    ((remove_fn_t)r_ip_funcs_p[1720 / 4])(env, 1);

    if (fields[83] == 2) {
        uint8_t *msg = ((alloc_fn_t)r_modules_funcs_p[200 / 4])(
            520, 0, 255, 2);
        uint8_t handle = fields[82];
        volatile uint8_t *payload = msg;
        payload[1] = 0;
        payload[0] = handle;
        ((send_fn_t)r_modules_funcs_p[224 / 4])(msg);
        return ((next_fn_t)r_ip_funcs_p[716 / 4])(index);
    }

    uint8_t priority = fields[22];
    uint8_t increment = ((const volatile uint8_t *)rwip_priority)[19];
    uint8_t handle = fields[82];
    fields[22] = (uint8_t)(priority + increment);
    return ((next_fn_t)r_ip_funcs_p[768 / 4])(handle);
}
