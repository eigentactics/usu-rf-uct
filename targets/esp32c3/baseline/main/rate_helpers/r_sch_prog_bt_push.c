/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t r_sch_prog_bt_push(void)
{
    /* Preserve the incoming value of a0, as the original does. */
    __asm__("ret");
}
