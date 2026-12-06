/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t phy_param[844];

typedef uint32_t alias_word_t __attribute__((__may_alias__));

__attribute__((used, noinline))
static uint32_t rf_cal_data_clear_impl(uint32_t incoming_a0)
{
    for (size_t offset = 0; offset < sizeof phy_param; offset += 4) {
        *(volatile alias_word_t *)(void *)(phy_param + offset) = 0;
    }

    volatile uint32_t *const reg_60008034 =
        (volatile uint32_t *)(uintptr_t)0x60008034u;
    volatile uint32_t *const reg_60008000 =
        (volatile uint32_t *)(uintptr_t)0x60008000u;
    volatile uint32_t *const reg_6002609c =
        (volatile uint32_t *)(uintptr_t)0x6002609cu;

    *reg_60008034 = *reg_60008034 & 0x07ffffffu;
    *reg_60008000 = *reg_60008000 & ~0x80u;
    *reg_6002609c = 42u;
    *reg_6002609c = 0u;

    return incoming_a0;
}

__attribute__((naked))
uint32_t rf_cal_data_clear(void)
{
    /* The original leaves a0 unchanged. Forward it as the helper's argument. */
    __asm__("tail rf_cal_data_clear_impl");
}
