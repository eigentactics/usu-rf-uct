/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int _do_wifi_disconnect(void);

int wifi_disconnect_process(void *arg)
{
    (void)arg;
    uint8_t mode = g_wifi_nvs->opmode;
    g_ic.init_state = 2;
    if ((mode & 0xfdu) != 1u) { /* not STA or APSTA */
        wifi_log(1, 3, 4, "not sta mode, return true\n");
        return -1;
    }
    if (g_ic.mesh_enabled != 0)
        return _do_wifi_disconnect();
    wifi_log(1, 4, 4, "Start wifi disconnect");
    (void)_do_wifi_disconnect();
    return 0;
}
