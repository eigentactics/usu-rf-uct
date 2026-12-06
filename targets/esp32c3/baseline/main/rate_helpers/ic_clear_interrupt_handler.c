/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"

extern uint32_t hal_deinit(void);

void ic_clear_interrupt_handler(void)
{
    g_osi_funcs_p->_ints_off(2);
    g_osi_funcs_p->_set_isr(1, 0, 0);
    g_osi_funcs_p->_clear_intr(0, 1);
    g_osi_funcs_p->_clear_intr(2, 1);
    (void)hal_deinit();
}
