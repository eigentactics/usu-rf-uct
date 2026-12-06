/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *volatile lld_test_env;
extern const volatile uint8_t rwip_priority[];

extern void r_ble_log_internal_x1(uint32_t format_address, uint32_t value);
extern uint32_t r_sch_arb_insert(void *event);

/* Model the raw RV32 a0 result of the original tail call. */
extern uint32_t r_assert_err(uint32_t condition, const char *file,
                             uint32_t line);

/*
 * Bind this symbol to the original .LC0 string. The disassembly supplies
 * the relocation but not the string bytes, and .LC0 is object-local.
 */
extern const char lld_test_evt_canceled_assert_file[] __asm__("w59_lld_test_LC0");

uint32_t r_lld_test_evt_canceled_cbk(void *event)
{
    volatile uint8_t *const bytes = event;

    if (lld_test_env != event) {
        (void)r_assert_err(0, lld_test_evt_canceled_assert_file, 446);
    }

    if (event == 0) {
        return r_assert_err(0, lld_test_evt_canceled_assert_file, 466);
    }

    const uint32_t high = bytes[42];
    const uint32_t low = bytes[38];
    r_ble_log_internal_x1(UINT32_C(0x40260168), (high << 8) | low);

    if (bytes[42] != 0) {
        (void)r_assert_err(0, lld_test_evt_canceled_assert_file, 453);
    }

    const uint8_t priority = bytes[22];
    const uint8_t increment = rwip_priority[13];
    bytes[22] = (uint8_t)(priority + increment);

    if (r_sch_arb_insert(event) != 0) {
        return r_assert_err(0, lld_test_evt_canceled_assert_file, 461);
    }

    return 0;
}
