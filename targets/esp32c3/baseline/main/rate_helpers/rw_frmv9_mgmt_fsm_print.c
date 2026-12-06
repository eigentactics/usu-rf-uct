/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t frmmgmt_fsm_print_start_v9;
extern uint32_t frmmgmt_fsm_data_last_v9;
extern int phy_printf(const char *, ...);

static uint32_t rw_frmv9_mgmt_fsm_print_impl(uint32_t incoming_a0)
    __asm__("rw_frmv9_mgmt_fsm_print_impl")
    __attribute__((used, noinline));

static uint32_t rw_frmv9_mgmt_fsm_print_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x60031450u;
    volatile const uint32_t *const status =
        (volatile const uint32_t *)(uintptr_t)0x60031454u;
    volatile uint32_t *const started = &frmmgmt_fsm_print_start_v9;
    volatile uint32_t *const last = &frmmgmt_fsm_data_last_v9;

    *control = *control | UINT32_C(0x80);
    *control = *control & ~UINT32_C(0x3f);

    uint32_t state = (*status >> 4) & UINT32_C(7);
    uint32_t result = incoming_a0;

    if (*started == 0) {
        *started = 1;
        result = (uint32_t)phy_printf("frmmgmt%x\n", (unsigned int)state);
    } else if (*last != state) {
        result = (uint32_t)phy_printf("frmmgmt%x\n", (unsigned int)state);
    }

    *last = state;
    return result;
}

__attribute__((naked))
uint32_t rw_frmv9_mgmt_fsm_print(void)
{
    /* The original leaves a0 unchanged when it does not print. */
    __asm__("tail rw_frmv9_mgmt_fsm_print_impl");
}
