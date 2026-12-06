/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_ip_funcs_p;

typedef uint8_t *scan_ptr_t __attribute__((__may_alias__));
typedef uint32_t scan_word_t __attribute__((__may_alias__));

typedef uint32_t (*clock_fn_t)(void);
typedef uint8_t (*remove_fn_t)(void *, bool);
typedef uint8_t (*insert_fn_t)(void *);

uint32_t r_lld_scan_restart(void)
{
    scan_ptr_t const volatile *env_slot =
        (scan_ptr_t const volatile *)lld_scan_env;
    void **const volatile *ip_slot = &r_ip_funcs_p;

    if (*env_slot == 0)
        return 12;

    for (unsigned i = 0; i < 2; ++i) {
        uint8_t *env = *env_slot;
        uint8_t *event = ((scan_ptr_t const volatile *)env)[i];

        if (event == 0 || ((const volatile uint8_t *)event)[60] != 0)
            continue;

        uint32_t now = ((clock_fn_t)(*ip_slot)[153])();

        if (((const volatile uint8_t *)event)[62] == 1)
            continue;

        scan_word_t volatile *time_slot =
            (scan_word_t volatile *)(event + 4);
        uint32_t delta = (*time_slot - now) & UINT32_C(0x0fffffff);

        if (delta <= 60 || delta > UINT32_C(0x08000000))
            continue;

        ((remove_fn_t)(*ip_slot)[430])(event, false);
        void **ip = *ip_slot;
        *time_slot = now;
        ((insert_fn_t)ip[428])(event);
    }

    return 0;
}
