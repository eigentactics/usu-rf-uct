/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The original returns with a0 unchanged. */
__attribute__((naked))
uint32_t r_ke_task_handler_end(void)
{
    __asm__("ret");
}
