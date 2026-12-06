/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t rv32_word __attribute__((__may_alias__));
typedef uint32_t (*call1_t)(uint32_t);
typedef uint32_t (*call3_t)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*diagnostic_t)(uint32_t, uint32_t, const char *, uint32_t);

static uint32_t load_word(const volatile void *p)
{
    return *(const volatile rv32_word *)p;
}

static uint32_t notify_instant_end(uint32_t message, uint32_t link)
{
    return ((call3_t)r_modules_funcs_p[228 / 4])(
        message, (link << 8) | 1u, 255u);
}

static uint32_t refresh_connection(uint32_t link, volatile uint8_t *env)
{
    (void)((call1_t)r_ip_funcs_p[844 / 4])(link);

    call3_t update = (call3_t)r_ip_funcs_p[964 / 4];
    uint32_t word = load_word(env + 100);
    uint32_t rate = env[148];
    return update(link, rate, word);
}

uint32_t r_lld_instant_proc_end(uint32_t link, uint32_t arg1, uint32_t arg2)
{
    volatile uint8_t *env =
        (volatile uint8_t *)(uintptr_t)load_word(lld_con_env + (link << 2));
    uint32_t result;

    (void)arg1;
    (void)arg2;

    switch (env[70]) {
    case 1:
        (void)notify_instant_end(527u, link);
        result = refresh_connection(link, env);
        break;
    case 2:
        result = notify_instant_end(528u, link);
        break;
    case 3:
        env[147] = env[53];
        env[148] = env[52];
        (void)refresh_connection(link, env);
        result = notify_instant_end(529u, link);
        break;
    default:
        /* The contents of the .LC0 diagnostic string were not supplied. */
        result = ((diagnostic_t)r_plf_funcs_p[16 / 4])(0u, 0u, "lld_con.c", 2326u);
        break;
    }

    env[70] = 0;
    return result;
}
