/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void ic_stop_extern_coex(void)
{
    coex_schm_status_bit_clear(COEX_SCHM_ST_TYPE_EXTERNAL_COEX, 1);
    coex_core_disable();
    hal_clr_extern_pti();
    hal_disable_extern_coex();
}
