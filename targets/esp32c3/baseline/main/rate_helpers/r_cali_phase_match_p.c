/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

/* The RV32 routine uses the value left in a0 by the ROM delay call. */
extern uint32_t ets_delay_us(uint32_t us);

typedef int32_t log_word_t __attribute__((__may_alias__));

static int phase_match_logging_enabled(void)
{
    return *(const volatile log_word_t *)(const void *)g_bt_plf_log_level > 2;
}

uint32_t r_cali_phase_match_p(void)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x600310f8u;
    uint32_t hi = 0;
    uint32_t lo = 0;
    uint32_t result;

    if (phase_match_logging_enabled())
        ets_printf("phase match cali!!\n");

    for (;;) {
        *reg &= ~1u;
        *reg = (*reg & ~0x700u) | (hi << 8);
        *reg = (*reg & ~0x70u) | (lo << 4);
        *reg |= 1u;

        result = ets_delay_us(1u);
        if ((*reg & 0x1000u) != 0u)
            break;

        if (lo < 3u) {
            ++lo;
        } else if (hi < 3u) {
            lo = 0;
            ++hi;
        } else {
            if (phase_match_logging_enabled())
                result = (uint32_t)ets_printf("phase match cali failed!\n");
            break;
        }
    }

    if (phase_match_logging_enabled())
        result = (uint32_t)ets_printf("hi%d, lo%d\n", (int)hi, (int)lo);

    return result;
}
