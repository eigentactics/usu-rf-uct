/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void burnin_rtc_init(void);
extern void burnin_test_func(void);
extern uint32_t GetStopCmd(void);
extern int phy_printf(const char *, ...);

uint32_t burn_in_test(void)
{
    burnin_rtc_init();

    do {
        phy_printf("\nnew loop begin:\n\n");
        burnin_test_func();
    } while (GetStopCmd() != 0);

    return 0;
}
