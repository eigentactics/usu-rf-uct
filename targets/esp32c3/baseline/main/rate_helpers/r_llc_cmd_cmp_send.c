/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*send_fn)(void *);
typedef uint16_t __attribute__((__may_alias__)) aliased_u16;

uint32_t r_llc_cmd_cmp_send(void *arg, uint32_t arg2, uint32_t status)
{
    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];
    unsigned char *evt = alloc(0x1101u, arg, arg2, 4u);

    *(volatile unsigned char *)evt = (unsigned char)status;
    void **ip_funcs = *(void **volatile *)&r_ip_funcs_p;
    *(volatile aliased_u16 *)(evt + 2) = (uint16_t)(uintptr_t)arg;

    return ((send_fn)ip_funcs[35])(evt);
}
