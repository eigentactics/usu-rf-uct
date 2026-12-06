/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "pp/pm.h"

extern uint8_t g_mesh_init_ps_type;
extern uint8_t g_mesh_is_root;
extern uint8_t g_mesh_is_started;

uint32_t pm_sleep_for(uint32_t addr)
{
    if (g_mesh_is_started != 0 && g_mesh_is_root == 0) {
        uint32_t ps_type;

        /* The original loads a full word despite the byte declaration. */
#ifndef __riscv
        ps_type = *(const volatile uint32_t *)(const void *)&g_mesh_init_ps_type;
#else /* __riscv */
        __asm__ volatile ("lw %0, 0(%1)"
                          : "=r"(ps_type)
                          : "r"(&g_mesh_init_ps_type)
                          : "memory");
#endif /* __riscv */
        if (ps_type != 0)
            goto compare;
    }

    if (g_pm.started == 0)
        return 0;

compare:
    return (uint32_t)(memcmp((const void *)(uintptr_t)addr, g_pm.bssid,
                            sizeof(g_pm.bssid)) == 0);
}
