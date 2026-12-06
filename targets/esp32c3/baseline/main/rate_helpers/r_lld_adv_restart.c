/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t __attribute__((__may_alias__)) adv_halfword;
typedef uint32_t __attribute__((__may_alias__)) adv_word;

typedef uint32_t (*restart_enter_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*restart_report_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*restart_leave_fn)(uint32_t);

uint32_t r_lld_adv_restart(uint32_t id, uint32_t duration, uint32_t limit)
{
    uint32_t result = ((restart_enter_fn)r_osi_funcs_p[5])(id, duration, limit);
    uint32_t address = *(const volatile adv_word *)(lld_adv_env + (id << 2));

    if (address != 0) {
        volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)address;
        uint16_t flags = *(const volatile adv_halfword *)(env + 116);
        uint32_t deadline = UINT32_MAX;

        env[134] = 0;
        *(volatile adv_halfword *)(env + 120) = (uint16_t)limit;

        if ((flags & 8u) != 0) {
            deadline = (*(const volatile adv_word *)(env + 4) + 4096u)
                     & 0x0fffffffu;
        } else if (duration != 0) {
            deadline = (*(const volatile adv_word *)(env + 4) + (duration << 5))
                     & 0x0fffffffu;
        }

        *(volatile adv_word *)(env + 88) = deadline;
    } else {
        result = ((restart_report_fn)r_plf_funcs_p[2])(0, "lld_adv.c", 0xec8u);
    }

    return ((restart_leave_fn)r_osi_funcs_p[6])(result);
}
