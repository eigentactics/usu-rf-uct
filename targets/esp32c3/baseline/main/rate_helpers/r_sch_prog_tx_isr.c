/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_prog_env[];
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*base_fn)(uint32_t);
typedef uint32_t (*check_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*tx_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t report_check(uint32_t line)
{
    return ((check_fn)r_plf_funcs_p[2])(0, "sch_prog.c", line);
}

uint32_t r_sch_prog_tx_isr(void)
{
    uint32_t offset = (uint32_t)((volatile uint8_t *)sch_prog_env)[256] << 4;
    uint8_t *entry = sch_prog_env + offset;

    uint32_t result = ((base_fn)r_plf_funcs_p[47])(0) + offset;
    uint16_t flags = *(const volatile alias_u16 *)(uintptr_t)result;

    if ((flags & 0x30u) == 0)
        result = report_check(415);

    if (((volatile uint8_t *)sch_prog_env)[258] == 0)
        result = report_check(419);

    if (((volatile uint8_t *)entry)[12] == 0)
        result = report_check(422);

    uint32_t callback = *(const volatile alias_u32 *)(entry + 4);
    if (callback != 0) {
        uint32_t arg1 = *(const volatile alias_u32 *)(entry + 8);
        uint32_t arg0 = *(const volatile alias_u32 *)entry;
        return ((tx_fn)(uintptr_t)callback)(arg0, arg1, 3);
    }

    return result;
}
