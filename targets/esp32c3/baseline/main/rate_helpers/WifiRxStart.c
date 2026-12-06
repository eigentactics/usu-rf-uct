/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern uint32_t noise_check_loop(uint32_t, uint32_t);
extern void do_rx_poll(uint32_t);

uint32_t WifiRxStart(uint32_t arg)
{
    (void)noise_check_loop(1u, 1u);

    /* Offset 148 is slot 37 on RV32 ILP32. */
    ((void (*)(uint32_t))g_phyFuns[37])(1u);

    do_rx_poll(arg);
    return noise_check_loop(1u, 1u);
}
