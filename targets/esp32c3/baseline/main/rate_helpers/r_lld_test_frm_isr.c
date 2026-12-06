/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_test_env[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint8_t *env_ptr_alias __attribute__((__may_alias__));
typedef uint16_t u16_alias __attribute__((__may_alias__));

typedef void (*remove_fn)(void *, uint32_t);
typedef uint32_t (*insert_fn)(void *);
typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(void *);
typedef void *(*lookup_fn)(uint32_t);
typedef uint32_t (*finish_fn)(uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);

uint32_t r_lld_test_frm_isr(void *unused, uint32_t flag)
{
    uint8_t *env = *(const volatile env_ptr_alias *)(const void *)lld_test_env;
    (void)unused;

    if (env == 0)
        return ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_test.c", 552);

    volatile uint8_t *state = env;
    ((remove_fn)r_ip_funcs_p[1720 / 4])(env, 1);

    if (state[42] == 2) {
        uint8_t *msg = ((alloc_fn)r_modules_funcs_p[200 / 4])(522, 0, 255, 4);
        *(volatile uint8_t *)msg = 0;

        uint16_t count = 0;
        if (state[38] == 0) {
            const uint8_t *base = ((lookup_fn)r_plf_funcs_p[188 / 4])(1024);
            count = *(const volatile u16_alias *)(base + 74);
        }

        *(volatile u16_alias *)(msg + 2) = count;
        ((send_fn)r_modules_funcs_p[224 / 4])(msg);
        return ((finish_fn)r_ip_funcs_p[500 / 4])(1);
    }

    const volatile uint8_t *priority = rwip_priority;
    uint8_t step = priority[13];
    uint8_t next = flag ? (uint8_t)(state[22] + step) : priority[12];

    state[22] = next;
    *(volatile u16_alias *)(env + 20) = (uint16_t)(0x6000u | (step & 0x0fu));

    if (((insert_fn)r_ip_funcs_p[1712 / 4])(env) == 0) {
        state[42] = 0;
        return 0;
    }

    return ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_test.c", 546);
}
