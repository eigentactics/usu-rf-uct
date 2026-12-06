/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llc_env[];

typedef uint32_t rv32_word __attribute__((__may_alias__));
typedef uint16_t rv32_half __attribute__((__may_alias__));

typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*init_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*send_fn)(void *);

uint32_t r_phy_upd_proc_start(void *arg)
{
    uint32_t link = (uint32_t)(uintptr_t)arg;
    uint32_t task = (link << 8) | UINT32_C(1);
    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *proc = alloc(270, task, task, 20);

    *(volatile uint8_t *)(proc + 4) = 9;
    ((init_fn)r_ip_funcs_p[1668 / 4])(proc, link, 0);

    *(volatile rv32_word *)(void *)proc =
        (uint32_t)(uintptr_t)r_ip_funcs_p[1612 / 4];

    uintptr_t slot = (uintptr_t)llc_env + (link << 2);
    const volatile uint8_t *env =
        (const volatile uint8_t *)(uintptr_t)*(const volatile rv32_word *)slot;

    *(volatile uint8_t *)(proc + 11) = env[39];
    uint8_t phy = env[38];
    *(volatile rv32_half *)(void *)(proc + 16) = 0;
    *(volatile uint8_t *)(proc + 14) = 0;
    *(volatile uint8_t *)(proc + 10) = phy;

    return ((send_fn)r_modules_funcs_p[224 / 4])(proc);
}
