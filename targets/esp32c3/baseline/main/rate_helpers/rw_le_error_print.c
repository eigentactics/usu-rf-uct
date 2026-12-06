/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t le_error_print_start;
extern uint32_t le_error_data_last;
extern int phy_printf(const char *, ...);

static uint32_t rw_le_error_print_impl(uint32_t incoming_a0)
    __attribute__((used, noinline));

static uint32_t rw_le_error_print_impl(uint32_t incoming_a0)
{
    uint32_t error =
        *(volatile const uint32_t *)(uintptr_t)0x60031260u & 0x003fffffu;
    volatile uint32_t *const started = &le_error_print_start;
    volatile uint32_t *const last = &le_error_data_last;
    uint32_t result = incoming_a0;

    if (*started == 0u) {
        *started = 1u;
        result = (uint32_t)phy_printf("error%x\n", (unsigned int)error);
    } else if (*last != error) {
        result = (uint32_t)phy_printf("error%x\n", (unsigned int)error);
    }

    *last = error;
    return result;
}

/* The original leaves the incoming a0 untouched when it does not print. */
__attribute__((naked))
uint32_t rw_le_error_print(void)
{
    __asm__("tail rw_le_error_print_impl");
}
