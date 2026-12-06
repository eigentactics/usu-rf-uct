/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void bb_intr_handl(void);

void ic_bb_check_noise_init(void)
{

    wifi_log(6, 0x800, 3, "bb noise check init");

    g_osi_funcs_p->_set_isr(9, (void *)bb_intr_handl, (void *)0);
    g_osi_funcs_p->_ints_on(UINT32_C(0x200));
}
