/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef int32_t log_level_word __attribute__((__may_alias__));

static uint32_t rw_rf_le_exit_test_mode_impl(uint32_t result)
    __asm__("rw_rf_le_exit_test_mode_impl");

static __attribute__((__used__, __noinline__)) uint32_t
rw_rf_le_exit_test_mode_impl(uint32_t result)
{
    volatile uint32_t *const phase = (volatile uint32_t *)(uintptr_t)0x600310f8u;
    volatile uint32_t *const rx2 = (volatile uint32_t *)(uintptr_t)0x60031098u;
    volatile uint32_t *const rx3 = (volatile uint32_t *)(uintptr_t)0x6003109cu;
    const volatile log_level_word *const log_level =
        (const volatile log_level_word *)(const void *)g_bt_plf_log_level;

    *phase = *phase & 0xfffff7ffu;
    if (*log_level > 2) {
        result = (uint32_t)ets_printf(
            "clear <reg_force_usecswinsz> for phasematchp reg\n");
    }

    *rx2 = (*rx2 & 0xff00ffffu) | 0x00020000u;

    uint32_t rx3_value = *rx3;
    int32_t level = *log_level;
    *rx3 = (rx3_value & 0xff80ffffu) | 0x00020000u;

    if (level > 2) {
        int field2 = (int)((*rx2 >> 16) & 0xffu);
        int field3 = (int)((*rx3 >> 16) & 0x7fu);
        return (uint32_t)ets_printf(
            "set rfrxtmda2 %d, set rfrxtmda3 %d\n", field2, field3);
    }

    return result;
}

/* If neither log call runs, the original returns the incoming a0 unchanged. */
__attribute__((__naked__)) uint32_t rw_rf_le_exit_test_mode(void)
{
    __asm__("tail rw_rf_le_exit_test_mode_impl");
}
