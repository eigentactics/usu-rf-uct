/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void coex_schm_deinit(void)
{
    g_coa_funcs_p->_timer_done(coex_schm_env.timer);
}
