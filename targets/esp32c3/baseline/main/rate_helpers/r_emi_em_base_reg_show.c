/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef int32_t __attribute__((__may_alias__)) log_word_t;

static uint32_t __attribute__((__used__, __noinline__))
emi_base_reg_show_impl(uint32_t result)
{
    for (int i = 0; i < 56; ++i) {
        if (*(const volatile log_word_t *)(const void *)g_bt_plf_log_level > 2) {
            uintptr_t addr = (uintptr_t)0x60031204u + 4u * (unsigned)i;
            if (i >= 48)
                addr += 28u;

            const volatile uint32_t *reg = (const volatile uint32_t *)addr;
            uint32_t first = *reg;
            uint32_t second = *reg;

            result = (uint32_t)ets_printf(
                "EM_BASE_REG[%d], %04x, %08x\n",
                i,
                (unsigned)((first >> 18) << 2),
                (unsigned)(0x3fc00000u | ((second << 2) & 0x000ffffcu)));
        }
    }

    return result;
}

uint32_t __attribute__((__naked__)) r_emi_em_base_reg_show(void)
{
    /* With no printf call, the original leaves the incoming a0 unchanged. */
    __asm__("tail emi_base_reg_show_impl");
}
