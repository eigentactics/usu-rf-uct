/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pktc_fsm_print_start_v9;
extern uint32_t pktc_fsm_data_last_v9;
extern int phy_printf(const char *, ...);

static __attribute__((used, noinline, noclone))
uint32_t rw_frmv9_pktc_fsm_print_impl(uint32_t result)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x60031450u;
    volatile const uint32_t *const status =
        (volatile const uint32_t *)(uintptr_t)0x60031454u;
    volatile uint32_t *const started = &pktc_fsm_print_start_v9;
    volatile uint32_t *const last = &pktc_fsm_data_last_v9;

    uint32_t value = *control;
    *control = value | 0x80u;
    value = *control;
    *control = (value & ~UINT32_C(0x3f)) | 2u;

    const uint32_t state = *status & 0x1fu;
    if (*started == 0u) {
        *started = 1u;
        result = (uint32_t)phy_printf("pktc%x\n", (unsigned int)state);
    } else if (*last != state) {
        result = (uint32_t)phy_printf("pktc%x\n", (unsigned int)state);
    }

    *last = state;
    return result;
}

/* When no message is printed, the original leaves incoming a0 unchanged. */
__attribute__((naked))
uint32_t rw_frmv9_pktc_fsm_print(void)
{
    __asm__("tail rw_frmv9_pktc_fsm_print_impl");
}
