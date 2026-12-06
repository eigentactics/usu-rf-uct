/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_prog_env[];
extern void **r_plf_funcs_p;

typedef uint16_t isr_halfword_t __attribute__((__may_alias__));
typedef uint32_t isr_word_t __attribute__((__may_alias__));

typedef uint32_t (*isr_get_base_fn)(uint32_t);
typedef uint32_t (*isr_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*isr_rx_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t isr_assert_at(uint32_t line)
{
    isr_assert_fn report = (isr_assert_fn)(uintptr_t)r_plf_funcs_p[2];
    return report(0, "sch_prog.c", line);
}

uint32_t r_sch_prog_rx_isr(void)
{
    volatile uint8_t *env = sch_prog_env;
    uint32_t offset = (uint32_t)env[256] << 4;
    isr_get_base_fn get_base = (isr_get_base_fn)(uintptr_t)r_plf_funcs_p[47];
    uint32_t result = get_base(0) + offset;

    if ((*(const volatile isr_halfword_t *)(uintptr_t)result & 0x30u) == 0)
        result = isr_assert_at(382);

    if (env[258] == 0)
        result = isr_assert_at(386);

    volatile uint8_t *entry = env + offset;
    if (entry[12] == 0)
        result = isr_assert_at(389);

    uint32_t callback = *(const volatile isr_word_t *)(entry + 4);
    if (callback != 0) {
        uint32_t arg1 = *(const volatile isr_word_t *)(entry + 8);
        uint32_t arg0 = *(const volatile isr_word_t *)entry;
        return ((isr_rx_fn)(uintptr_t)callback)(arg0, arg1, 2);
    }

    return result;
}
