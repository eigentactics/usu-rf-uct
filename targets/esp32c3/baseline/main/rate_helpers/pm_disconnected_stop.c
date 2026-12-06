/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern void pm_disable_disconnected_sleep_delay_timer(void);
extern void wifi_gpio_debug(uint32_t, uint32_t);

uint32_t pm_disconnected_stop(void)
{
    void *entry = (void *)g_osi_funcs_p->_timer_disarm;
    g_pm.wake_refs = 0;

    /* Capture the callback's raw a0, which is returned on the early path. */
#ifndef __riscv
    uint32_t a0 = ((uint32_t (*)(void *))entry)(&g_pm.coex_slice_timer);
#else /* __riscv */
    register uintptr_t a0 __asm__("a0") = (uintptr_t)&g_pm.coex_slice_timer;
    __asm__ volatile (
        "jalr ra, 0(%[entry])"
        : "+r"(a0)
        : [entry] "r"(entry)
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
#endif /* __riscv */

    if (g_pm.disconnected_state == PM_DISCONNECTED_OFF)
        return (uint32_t)a0;

    pm_disable_disconnected_sleep_delay_timer();
    g_pm.disconnected_state = PM_DISCONNECTED_ENABLED;
    wifi_gpio_debug(3, 0);
    wifi_gpio_debug(4, 1);

    /* Leave the last debug call's argument registers as-is for the update. */
#ifndef __riscv
    wifi_gpio_debug(5, 1); extern uint32_t pm_update_by_connectionless_status(void); a0 = pm_update_by_connectionless_status();
#else /* __riscv */
    a0 = 5;
    register uintptr_t a1 __asm__("a1") = 1;
    __asm__ volatile (
        "call wifi_gpio_debug\n\t"
        "call pm_update_by_connectionless_status"
        : "+r"(a0), "+r"(a1)
        :
        : "ra", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
#endif /* __riscv */

    return (uint32_t)a0;
}
