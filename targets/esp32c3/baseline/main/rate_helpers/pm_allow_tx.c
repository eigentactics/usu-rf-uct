/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;
extern uint8_t g_mesh_init_ps_type;

/* While PM dozes, only frames for the interface PM runs on are held. */
uint32_t pm_allow_tx(uint32_t iface)
{
    const volatile struct pm *pm = &g_pm;
    const volatile uint8_t *root = &g_mesh_is_root;
    uint8_t started = *(const volatile uint8_t *)&g_mesh_is_started;
    uint8_t state = pm->state;

    if (started != 0 && *root == 0) {
        uint32_t ps_type;

        /* The original reads a full word despite the byte declaration. */
#ifndef __riscv
        ps_type = *(const volatile uint32_t *)(const void *)&g_mesh_init_ps_type;
#else /* __riscv */
        __asm__ volatile ("lw %0, 0(%1)"
                          : "=r" (ps_type)
                          : "r" (&g_mesh_init_ps_type)
                          : "memory");
#endif /* __riscv */

        if (ps_type != 0) {
            if (state == PM_STATE_WAKE)
                return 1;
            if (*root == 0)
                return 0;
            return (uint32_t)pm->ifx != iface;
        }
    }

    if (state == PM_STATE_WAKE)
        return 1;
    return (uint32_t)pm->ifx != iface;
}
