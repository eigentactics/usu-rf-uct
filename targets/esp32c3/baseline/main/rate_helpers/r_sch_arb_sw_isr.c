/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_arb_env[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*arb_list_fn)(void *);
typedef uint32_t (*arb_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*arb_callback_fn)(void *);
typedef uint32_t arb_word __attribute__((__may_alias__));

uint32_t r_sch_arb_sw_isr(void)
{
    void *const list = sch_arb_env + 12;
    uint32_t a0 = ((arb_list_fn)(uintptr_t)r_modules_funcs_p[20])(list);
    uint8_t remaining = (uint8_t)a0;

    while (remaining != 0 && remaining < 128) {
        a0 = ((arb_list_fn)(uintptr_t)r_modules_funcs_p[16])(list);
        const uintptr_t element = (uintptr_t)a0;

        if (element == 0) {
            a0 = ((arb_assert_fn)(uintptr_t)r_plf_funcs_p[2])(
                0, "sch_arb.c", 979);
        }

        const arb_word callback = *(const arb_word *)(element + 32);
        if (callback != 0)
            a0 = ((arb_callback_fn)(uintptr_t)callback)((void *)element);

        --remaining;
    }

    return a0;
}
