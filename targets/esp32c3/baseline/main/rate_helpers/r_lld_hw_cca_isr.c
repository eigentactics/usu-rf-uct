/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_modules_funcs_p;

typedef uintptr_t __attribute__((__may_alias__)) cca_address_t;
typedef uint32_t (*cca_dispatch_t)(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_hw_cca_isr(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    uint8_t *env = p_lld_env;

    *(volatile uint8_t *)(env + 260) = (uint8_t)arg0;
    *(volatile uint8_t *)(env + 261) = (uint8_t)arg1;

    uintptr_t base = *(const volatile cca_address_t *)(env + 276);
    *(volatile uint8_t *)(base + (uintptr_t)arg1) = (uint8_t)arg2;

    cca_dispatch_t dispatch = (cca_dispatch_t)r_modules_funcs_p[66];
    return dispatch(14u, arg1, arg2);
}
