/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_test_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern uint32_t r_lld_test_frm_isr(void *, void *);

typedef uint8_t *env_pointer_t __attribute__((__may_alias__));
typedef uint16_t halfword_t __attribute__((__may_alias__));

typedef void (*assert_fn_t)(uint32_t, const char *, uint32_t);
typedef void (*stop_fn_t)(void *, uint32_t);
typedef void *(*alloc_fn_t)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void *(*lookup_fn_t)(uint32_t);
typedef void (*send_fn_t)(void *);
typedef uint32_t (*finish_fn_t)(uint32_t);

__attribute__((section(".iram1.1")))
uint32_t r_lld_test_frm_isr_hack(void *arg0, void *arg1)
{
    env_pointer_t volatile *const env_slot =
        (env_pointer_t volatile *)(void *)lld_test_env;

    if (*env_slot == 0)
        ((assert_fn_t)r_plf_funcs_p[8 / 4])(0, "lld_test.c", 153);

    uint8_t *env = *env_slot;
    *(volatile uint32_t *)(uintptr_t)0x600310d0u = 0;

    if (env[42] != 2 || env[38] != 1)
        return r_lld_test_frm_isr(arg0, arg1);

    ((stop_fn_t)r_ip_funcs_p[1720 / 4])(env, 1);

    uint8_t *message =
        ((alloc_fn_t)r_modules_funcs_p[200 / 4])(522, 0, 255, 4);
    message[0] = 0;

    const uint8_t *source = ((lookup_fn_t)r_plf_funcs_p[188 / 4])(1024);
    halfword_t value = *(const volatile halfword_t *)(source + 68);
    *(volatile halfword_t *)(message + 2) = value;

    ((send_fn_t)r_modules_funcs_p[224 / 4])(message);
    return ((finish_fn_t)r_ip_funcs_p[500 / 4])(1);
}
