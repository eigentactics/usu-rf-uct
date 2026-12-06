/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"

#define ESP_OK 0
#define ESP_ERR_NO_MEM 0x101

extern void wifi_log(int, int, int, const char *, ...);
extern void pm_beacon_offset_funcs_init(void);

int pm_funcs_init(void)
{
    ptr_beacon_offset_funcs =
        g_osi_funcs_p->_calloc_internal(1, sizeof *ptr_beacon_offset_funcs);

    if (ptr_beacon_offset_funcs == NULL) {
        wifi_log(6, 1, 1, "alloc pm_beacon_offset fail\n");
        return ESP_ERR_NO_MEM;
    }

    pm_beacon_offset_funcs_init();
    return ESP_OK;
}
