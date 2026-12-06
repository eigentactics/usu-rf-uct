/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t t0_start_toggle(void)
{
    /* Preserve incoming a0 and return directly from __start_toggle. */
    __asm__(
        "li a1, 0\n\t"
        "tail __start_toggle\n\t"
    );
}
