/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef int32_t log_level_word __attribute__((__may_alias__));

#define MMIO32(address) (*(volatile uint32_t *)(uintptr_t)(address))

static inline int32_t read_log_level(void)
{
    return *(const volatile log_level_word *)(const void *)g_bt_plf_log_level;
}

static uint32_t __attribute__((__used__, __noinline__))
rw_rf_le_enter_test_mode_impl(uint32_t result)
{
    uint32_t value = MMIO32(0x600310f8u);
    MMIO32(0x600310f8u) = value | 0x00000800u;

    if (read_log_level() > 2)
        result = (uint32_t)ets_printf(
            "set <reg_force_usecswinsz> for phasematchp reg\n");

    value = MMIO32(0x60031098u);
    MMIO32(0x60031098u) = (value & 0xff00ffffu) | 0x00320000u;

    value = MMIO32(0x6003109cu);
    int32_t log_level = read_log_level();
    MMIO32(0x6003109cu) = (value & 0xff80ffffu) | 0x00320000u;

    if (log_level > 2) {
        uint32_t rfrxtmda2 = MMIO32(0x60031098u);
        uint32_t rfrxtmda3 = MMIO32(0x6003109cu);
        return (uint32_t)ets_printf("set rfrxtmda2 %d, set rfrxtmda3 %d\n",
                                   (int)((rfrxtmda2 >> 16) & 0xffu),
                                   (int)((rfrxtmda3 >> 16) & 0x7fu));
    }

    return result;
}

/* Forward the incoming a0: the original returns it if neither log runs. */
uint32_t __attribute__((__naked__)) rw_rf_le_enter_test_mode(void)
{
    __asm__ volatile("tail rw_rf_le_enter_test_mode_impl");
}
