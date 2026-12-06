/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/timer.h"

extern pp_timer_post_cb_t s_timer_post;

void pp_timer_register_post_cb(pp_timer_post_cb_t cb)
{
    s_timer_post = cb;

    /* Match the original a0 value on return despite the void prototype. */
#ifndef __riscv

#else /* __riscv */
    __asm__ volatile ("li a0, 0" ::: "a0", "memory");
#endif /* __riscv */
}
