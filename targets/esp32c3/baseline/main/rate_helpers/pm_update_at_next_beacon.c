/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifdef __riscv
#include <stddef.h>
#endif /* __riscv */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
#include "pp/pm.h"
#ifndef __riscv
extern void hal_disable_sta_beacon_filter(void);
#endif /* ! __riscv */

#ifdef __riscv
/* The offsets the assembly below hard-codes. */
_Static_assert(offsetof(struct pm, tbtt_update_pending) == 18, "g_pm+18");
_Static_assert(offsetof(struct pm_cfg, hw_beacon_filter) == 2, "g_pm_cfg+2");

__attribute__((naked))
#endif /* __riscv */
uint32_t pm_update_at_next_beacon(void)
{
#ifndef __riscv
    g_pm.tbtt_update_pending = 1;
    if (g_pm_cfg.hw_beacon_filter != 0)
        hal_disable_sta_beacon_filter();
    return 0;
#else /* __riscv */
    /* g_pm.tbtt_update_pending = 1; with g_pm_cfg.hw_beacon_filter set,
       tail-call hal_disable_sta_beacon_filter(). Leave a0 untouched on
       both paths, including the tail call. */
    __asm__ volatile (
        "lui a5, %hi(g_pm+18)\n\t"
        "li a4, 1\n\t"
        "sb a4, %lo(g_pm+18)(a5)\n\t"
        "lui a5, %hi(g_pm_cfg+2)\n\t"
        "lbu a5, %lo(g_pm_cfg+2)(a5)\n\t"
        "beqz a5, 1f\n\t"
        "tail hal_disable_sta_beacon_filter\n\t"
        "1:\n\t"
        "ret\n\t"
    );
#endif /* __riscv */
}
