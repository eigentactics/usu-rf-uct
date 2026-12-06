/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/osi_funcs.h"
#include "pp/trc.h"

int trc_deinit(void)
{
    for (size_t i = 0; i < TRC_SLOTS; ++i) {
        if (g_per_conn_trc[i] != NULL) {
            g_osi_funcs_p->_free(g_per_conn_trc[i]);
            g_per_conn_trc[i] = NULL;
        }
    }
    return 0;
}
