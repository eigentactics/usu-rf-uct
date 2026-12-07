/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * The graded body alone: the oracle compiles this file as it is (scan_queue_abi.h supplies the OSI
 * table layout when ESP-IDF's header is not on the include path). The board self-test is in
 * check_bss_queue_diag.c; the stock-scan call counter of the C3_REPLACE_CHECK_BSS_QUEUE pilot is in
 * check_bss_queue_pilot.c (that build renames this body).
 */
#include "scan_queue_abi.h"

int check_bss_queue(const uint8_t *bssid)
{
    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    int found = find_bss_locked(bssid) != NULL;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
    return found;
}
