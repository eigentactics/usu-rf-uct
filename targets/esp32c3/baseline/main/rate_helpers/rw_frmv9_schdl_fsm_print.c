/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t frmschdl_fsm_print_start_v9;
extern uint32_t frmschdl_fsm_data_last_v9;
extern int phy_printf(const char *, ...);

static uint32_t schdl_fsm_print_impl(uint32_t incoming_a0)
    __asm__("rw_frmv9_schdl_fsm_print_impl")
    __attribute__((used, noinline));

static uint32_t schdl_fsm_print_impl(uint32_t incoming_a0)
{
    static const char *const formats[16] = {
        [0]  = "FS_IDLE\n",
        [1]  = "FS_FETCH\n",
        [2]  = "FS_FETCH_D\n",
        [3]  = "FS_UPST_W4S\n",
        [4]  = "FS_UPST_W4S_D\n",
        [5]  = "FS_RDCMP\n",
        [6]  = "FS_RDCMP_D\n",
        [7]  = "FS_W4TS\n",
        [8]  = "FS_W4TS_D\n",
        [9]  = "FS_UPST_SKP\n",
        [15] = "FS_DEAD\n"
    };
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x60031450u;
    volatile const uint32_t *const status =
        (volatile const uint32_t *)(uintptr_t)0x60031454u;
    volatile uint32_t *const started = &frmschdl_fsm_print_start_v9;
    volatile uint32_t *const last = &frmschdl_fsm_data_last_v9;
    uint32_t result = incoming_a0;
    uint32_t state;
    int report;

    *control = *control | 0x80u;
    *control = *control & ~0x3fu;
    state = *status & 0x0fu;

    if (*started == 0u) {
        *started = 1u;
        report = 1;
    } else {
        report = (*last != state);
    }

    if (report && formats[state] != 0)
        result = (uint32_t)phy_printf(formats[state]);

    *last = state;
    return result;
}

/* The original leaves a0 unchanged on paths that do not call phy_printf. */
__attribute__((naked))
uint32_t rw_frmv9_schdl_fsm_print(void)
{
    __asm__("tail rw_frmv9_schdl_fsm_print_impl");
}
