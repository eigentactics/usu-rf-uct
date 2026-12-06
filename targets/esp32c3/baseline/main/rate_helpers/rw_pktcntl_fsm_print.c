/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pktcntl_fsm_print_start;
extern uint32_t pktcntl_fsm_data_last;
extern int phy_printf(const char *, ...);

static uint32_t rw_pktcntl_fsm_print_impl(uint32_t incoming_a0)
    __asm__("rw_pktcntl_fsm_print_impl") __attribute__((used, noinline));

static uint32_t rw_pktcntl_fsm_print_impl(uint32_t incoming_a0)
{
    static const char *const state_name[16] = {
        "PC_IDLE\n",
        "PC_BEFORETX\n",
        "PC_TXPREAMBLE\n",
        "PC_TXSYNC\n",
        "PC_TXHEADER\n",
        "PC_TXPAYLOAD\n",
        "PC_TXCRC\n",
        "PC_TXSTATUS\n",
        "PC_BEFORESYNC\n",
        "PC_RXSYNC\n",
        "PC_RXHEADER\n",
        "PC_RXPAYLOAD\n",
        "PC_RXCRC\n",
        "PC_RXRSSI\n",
        "PC_RXSTATUS\n",
        "PC_DEAD\n"
    };
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)0x60031250u;
    volatile uint32_t *const status = (volatile uint32_t *)(uintptr_t)0x60031254u;
    volatile uint32_t *const started = &pktcntl_fsm_print_start;
    volatile uint32_t *const last = &pktcntl_fsm_data_last;

    uint32_t value = *control;
    *control = value | 0x80u;
    value = *control;
    *control = (value & ~0x3fu) | 2u;

    uint32_t state = *status & 0xfu;
    uint32_t result = incoming_a0;

    if (*started == 0u) {
        *started = 1u;
        result = (uint32_t)phy_printf(state_name[state]);
    } else if (*last != state) {
        result = (uint32_t)phy_printf(state_name[state]);
    }

    *last = state;
    return result;
}

/* The original leaves a0 unchanged on the path that does not print.
   Forward that register to the C implementation without a prologue. */
__attribute__((naked))
uint32_t rw_pktcntl_fsm_print(void)
{
    __asm__("tail rw_pktcntl_fsm_print_impl");
}
