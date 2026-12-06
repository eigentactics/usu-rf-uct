/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void coex_rom_osi_funcs_deinit(void)
{
    if (coexist_funcs == NULL)
        return;

    g_coa_funcs_p->_free(coexist_funcs);
    coexist_funcs = NULL;
}
