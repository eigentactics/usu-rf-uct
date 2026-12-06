/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_error_print_start_v9;
extern uint32_t bt_error_data_last_v9;
extern uint32_t bt_error_reset;
extern int phy_printf(const char *, ...);

static uint32_t rw_bt_v9_error_print_impl(uint32_t incoming_a0)
    __asm__("rw_bt_v9_error_print_impl")
    __attribute__((used, noinline));

static uint32_t rw_bt_v9_error_print_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)0x60031460u;
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x60031400u;
    volatile uint32_t *const started = &bt_error_print_start_v9;
    volatile uint32_t *const last = &bt_error_data_last_v9;
    volatile uint32_t *const reset = &bt_error_reset;

    const uint32_t error = *status & 0x003fffffu;
    uint32_t result = incoming_a0;

    if (*started == 0u) {
        *started = 1u;
        result = (uint32_t)phy_printf("error %x\n", (unsigned int)error);
    } else if (*last != error) {
        result = (uint32_t)phy_printf("error %x\n", (unsigned int)error);
    }

    *last = error;
    if (error != 0u) {
        *control = *control | 0x80000000u;
        *reset = 1u;
    }

    return result;
}

/* When no message is printed, the original leaves the incoming a0 intact. */
__attribute__((naked))
uint32_t rw_bt_v9_error_print(void)
{
    __asm__("tail rw_bt_v9_error_print_impl");
}
