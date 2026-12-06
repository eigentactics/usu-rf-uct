/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
#include "pp/pm.h"
#ifdef __riscv

#define PM_STRINGIFY_(value) #value
#define PM_STRINGIFY(value) PM_STRINGIFY_(value)
#define PM_SEND_WAKE_NULL_OFFSET 0x120

_Static_assert(offsetof(struct pm, send_wake_null_on_channel) ==
               PM_SEND_WAKE_NULL_OFFSET, "send-wake-null asm offset");

/* The original leaves a0 unchanged, preserving its incoming value. */
__attribute__((naked))
#endif /* __riscv */
uint32_t pm_enable_send_wake_null_on_channel(void)
{
#ifndef __riscv
    g_pm.send_wake_null_on_channel = 1;
    return 0;
#else /* __riscv */
    __asm__(
        "lui a5, %hi(g_pm+" PM_STRINGIFY(PM_SEND_WAKE_NULL_OFFSET) ")\n\t"
        "li a4, 1\n\t"
        "sb a4, %lo(g_pm+" PM_STRINGIFY(PM_SEND_WAKE_NULL_OFFSET) ")(a5)\n\t"
        "ret"
    );
#endif /* __riscv */
}
