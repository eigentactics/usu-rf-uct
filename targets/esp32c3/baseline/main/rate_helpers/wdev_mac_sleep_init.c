/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/wdev.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void wdev_mac_sleep_init(void)
{
    void **const slot = &wDevMacSleep.reg_buf;

    if (*slot != NULL)
        return;

    void *buffer = g_osi_funcs_p->_malloc_internal(WDEV_MAC_REG_SAVE_SIZE);
    *slot = buffer;

    if (buffer == NULL)
        wifi_log(6u, 0x1000u, 2u, "Allocate MAC register memory fail");
    else
        wifi_log(6u, 0x1000u, 3u, "Allocate MAC register memory base addr(0x%08x).", buffer);
}
