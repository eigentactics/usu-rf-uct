/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t frmcntl_fsm_print_start_v9;
extern uint32_t frmcntl_fsm_data_last_v9;
extern int phy_printf(const char *, ...);

static uint32_t frmcntl_fsm_print_impl(uint32_t ret)
    __asm__("frmcntl_fsm_print_impl") __attribute__((used, noinline));

static uint32_t frmcntl_fsm_print_impl(uint32_t ret)
{
    static const char *const formats[] = {
        "FC_IDLE\n",
        "FC_READ_CS\n",
        "FC_MASTER\n",
        "FC_SLAVE\n",
        "FC_PAGE\n",
        "FC_PS\n",
        "FC_INQ\n",
        "FC_INQR\n",
        "FC_BC\n",
        "FC_BCSC\n",
        "FC_RFBUSY\n",
        "FC_ERROR\n"
    };
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)0x60031450u;
    volatile uint32_t *const status = (volatile uint32_t *)(uintptr_t)0x60031454u;
    volatile uint32_t *const started = &frmcntl_fsm_print_start_v9;
    volatile uint32_t *const last = &frmcntl_fsm_data_last_v9;

    uint32_t value = *control;
    *control = value | 0x80u;
    value = *control;
    *control = (value & ~0x3fu) | 1u;

    uint32_t state = (*status >> 4) & 0xfu;

    if (*started == 0u)
        *started = 1u;
    else if (*last == state)
        goto save_state;

    if (state < sizeof formats / sizeof formats[0])
        ret = (uint32_t)phy_printf(formats[state]);

save_state:
    *last = state;
    return ret;
}

/* The original leaves the incoming a0 unchanged when it does not print. */
__attribute__((naked))
uint32_t rw_frmv9_cntl_fsm_print(void)
{
    __asm__("tail frmcntl_fsm_print_impl");
}
