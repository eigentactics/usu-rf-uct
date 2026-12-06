/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t g_bt_plf_log_level[];
extern uint8_t sch_prog_env[];
extern int ets_printf(const char *, ...);

typedef uint8_t *(*reset_flag_getter_t)(void);
typedef int32_t log_level_word_t __attribute__((__may_alias__));

uint32_t r_sch_prog_hw_reset_try(void)
{
    reset_flag_getter_t get_reset_flag =
        (reset_flag_getter_t)r_ip_funcs_p[584];
    volatile uint8_t *reset_flag = get_reset_flag();
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x60031000u;
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)0x60031060u;

    uint32_t pending = *status & UINT32_C(0x00020001);
    *reset_flag = 0;

    if (pending != 0) {
        *control = *control | UINT32_C(0x80000000);
        while ((*control & UINT32_C(0x80000000)) != 0) {
        }

        int32_t log_level =
            *(const volatile log_level_word_t *)g_bt_plf_log_level;
        *reset_flag = 1;
        if (log_level > 1)
            return (uint32_t)ets_printf("nb_prog:%x\n", (int)sch_prog_env[0x102]);
    }

    return (uint32_t)(uintptr_t)reset_flag;
}
