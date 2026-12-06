/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"

int pm_coex_schm_process_restart(void)
{
    return g_osi_funcs_p->_coex_schm_process_restart();
}
