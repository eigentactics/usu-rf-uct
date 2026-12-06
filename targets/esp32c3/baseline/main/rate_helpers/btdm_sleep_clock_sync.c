/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t w57_arch_main_counter_0[];
extern void **r_plf_funcs_p;

typedef uint32_t (*sleep_clock_callback_t)(uint32_t, uint32_t,
                                           const char *, uint32_t);

uint32_t btdm_sleep_clock_sync(void)
{
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)0x60042000u;
    volatile uint32_t *const command =
        (volatile uint32_t *)(uintptr_t)0x60031050u;
    volatile uint32_t *const result =
        (volatile uint32_t *)(uintptr_t)0x60031054u;
    volatile uint32_t *const counter =
        (volatile uint32_t *)(void *)w57_arch_main_counter_0;

    if ((*status & 0x80u) == 0u) {
        *counter = 0u;
        return 0u;
    }

    uint32_t previous = *counter;
    *counter = previous + 1u;
    if (previous <= 999999u)
        return 1u;

    uint32_t raw_status = *status;
    *command = 0x87828180u;
    uint32_t raw_result = *result;

    if (((raw_status & 4u) | raw_result) == 0u) {
        *counter = 0u;
        return 0u;
    }

    sleep_clock_callback_t callback =
        (sleep_clock_callback_t)r_plf_funcs_p[3];
    /* The contents of .LC1 were not supplied. */
    return callback(raw_status, raw_result, "arch_main.c", 936u);
}
