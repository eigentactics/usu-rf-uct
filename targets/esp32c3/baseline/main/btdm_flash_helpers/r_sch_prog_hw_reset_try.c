/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The link must bind these aliases to the original anchor objects. */
extern volatile uint8_t reset_flag __asm__("w59_sch_prog_LANCHOR1");
extern const char reset_log_format[] __asm__("w59_sch_prog_LANCHOR2");

extern volatile int32_t g_bt_plf_log_level;
extern volatile uint8_t sch_prog_env[];
extern int ets_printf(const char *format, ...);

/*
 * Model a0 at the RV32 ABI boundary: the nonlogging paths leave it
 * unchanged, and the logging path returns with ets_printf's result in it.
 */
uint32_t r_sch_prog_hw_reset_try(uint32_t entry_a0)
{
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031060);
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031000);
    const uint32_t reset_bit = UINT32_C(0x80000000);

    const uint32_t initial_status = *status;
    reset_flag = 0;

    if ((initial_status & UINT32_C(0x00020001)) == 0)
        return entry_a0;

    *control = *control | reset_bit;
    while ((*control & reset_bit) != 0) {
    }

    reset_flag = 1;
    if (g_bt_plf_log_level > 1)
        return (uint32_t)ets_printf(reset_log_format, (int)sch_prog_env[0x102]);

    return entry_a0;
}
