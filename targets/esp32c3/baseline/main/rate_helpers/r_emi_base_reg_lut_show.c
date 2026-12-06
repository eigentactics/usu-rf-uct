/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t em_base_reg_lut[];
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

static uint32_t __attribute__((used, noinline))
emi_base_reg_lut_show_impl(uint32_t result)
{
    for (int i = 0; i < 51; ++i) {
        int32_t level;

        __asm__ volatile ("lw %0, 0(%1)"
                          : "=r"(level)
                          : "r"(g_bt_plf_log_level)
                          : "memory");

        if (level > 2) {
            const uint8_t *entry = em_base_reg_lut + 4 * i;
            unsigned int offset;
            unsigned int id;

            __asm__ volatile ("lhu %0, 2(%1)"
                              : "=r"(offset)
                              : "r"(entry)
                              : "memory");
            __asm__ volatile ("lbu %0, 0(%1)"
                              : "=r"(id)
                              : "r"(entry)
                              : "memory");

            result = (uint32_t)ets_printf(
                "EM_BASE_REG_LUT[%d], %02d, %04x\n", i, (int)id, offset);
        }
    }

    return result;
}

/* With no print calls, the original returns with incoming a0 unchanged. */
uint32_t __attribute__((naked)) r_emi_base_reg_lut_show(void)
{
    __asm__("tail emi_base_reg_lut_show_impl");
}
