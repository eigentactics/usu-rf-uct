/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t __toggle_service(uint32_t service)
{
    uintptr_t base;

    switch (service) {
    case 0:
        base = UINT32_C(0x6001f000);
        break;
    case 1:
        base = UINT32_C(0x60020000);
        break;
    default:
        __asm__ volatile ("lw a5, 0(zero)\n\t"
                          "ebreak"
                          ::: "a5", "memory");
        __builtin_unreachable();
    }

    volatile uint32_t *control = (volatile uint32_t *)base;
    volatile uint32_t *trigger =
        (volatile uint32_t *)(base + UINT32_C(0x7c));

    *control |= UINT32_C(0x400);
    *trigger |= UINT32_C(1);

    return service;
}
