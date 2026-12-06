/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/chm.h"
#include "net80211/osi_funcs.h"

extern void chm_end_op(uint32_t);

void chm_end_op_timeout_process(uint32_t arg)
{
    if (arg == 0)
        g_osi_funcs_p->_timer_disarm(g_chm->max_timer);

    chm_end_op(0);
}
