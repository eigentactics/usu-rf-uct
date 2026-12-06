/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void **g_osi_funcs_p;
extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

/* Keep the callback arguments in a0/a1 and jump through a2. */
#ifndef __riscv
static void keep_alive_disarm(void *timer, uint32_t delay, void *entry) { ((void (*)(void *, uint32_t))entry)(timer, delay); }
#else /* __riscv */
static __attribute__((__naked__, __noipa__))
void keep_alive_disarm(void *timer, uint32_t delay, void *entry)
{
    __asm__("jr a2");
}
#endif /* __riscv */

/* Keep the callback arguments in a0/a1/a2 and forward its raw a0 result. */
#ifndef __riscv
static uint32_t keep_alive_arm(void *timer, uint32_t delay, uint32_t repeat, void *entry) { return ((uint32_t (*)(void *, uint32_t, uint32_t))entry)(timer, delay, repeat); }
#else /* __riscv */
static __attribute__((__naked__, __noipa__))
uint32_t keep_alive_arm(void *timer, uint32_t delay, uint32_t repeat,
                        void *entry)
{
    __asm__("jr a3");
}
#endif /* __riscv */

static uint32_t keep_alive_impl(uint32_t incoming_a0)
    __asm__("keep_alive_impl");

static __attribute__((__used__, __noipa__))
uint32_t keep_alive_impl(uint32_t incoming_a0)
{
    uint32_t delay;

    if (g_pm_cfg.bss_max_idle_enable != 0) {
        uint32_t interval = *(const alias_u16 *)&g_pm_cfg.bss_max_idle_period;
        uint32_t elapsed = *(const alias_u32 *)&g_pm_cfg.bss_max_idle_margin;
        delay = interval * UINT32_C(1024000) - elapsed;
    } else {
        delay = *(const alias_u32 *)&g_pm_cfg.keep_alive_time;
        if (delay == 0)
            return incoming_a0;

        if (g_mesh_is_started != 0 && g_mesh_is_root == 0)
            delay = UINT32_C(3000000);
    }

    void *timer = &g_pm.keep_alive_timer;
    keep_alive_disarm(timer, delay, g_osi_funcs_p[228 / 4]);

    /* The disarm callback may replace the OSI table. */
    return keep_alive_arm(timer, delay, 0, g_osi_funcs_p[240 / 4]);
}

#ifndef __riscv
uint32_t pm_enable_keep_alive_timer(void) { return keep_alive_impl(0); }
#else /* __riscv */
__attribute__((__naked__))
uint32_t pm_enable_keep_alive_timer(void)
{
    /* The original zero-delay path returns without writing a0. */
    __asm__("tail keep_alive_impl");
}
#endif /* __riscv */
