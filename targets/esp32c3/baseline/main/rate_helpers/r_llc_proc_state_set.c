/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_llc_proc_state_set(void *proc, uint32_t unused, uint32_t state)
{
    (void)unused;
    ((unsigned char *)proc)[5] = (unsigned char)state;
    return (uint32_t)(uintptr_t)proc;
}
