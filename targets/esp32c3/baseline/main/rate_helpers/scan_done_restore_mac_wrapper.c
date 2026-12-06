/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void wifi_scan_restore_random_mac(void);
extern void (*g_rmac_original_scan_cb)(void *, uint32_t);

void scan_done_restore_mac_wrapper(void *arg, uint32_t status)
{
    wifi_scan_restore_random_mac();

    void (*callback)(void *, uint32_t) = g_rmac_original_scan_cb;
    if (callback != NULL) {
        g_rmac_original_scan_cb = NULL;
        callback(arg, status);
    }
}
