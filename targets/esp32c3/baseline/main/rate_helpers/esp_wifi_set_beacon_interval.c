/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"

extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern struct wifi_nvs *wifi_nvs_get(void);
extern int wifi_mesh_set_beacon_interval_progress(void *);
extern int ieee80211_ioctl(void *);

typedef struct {
    uint8_t opcode;
    uint8_t reserved_01[3];
    int (*handler)(void *);
    uint16_t field_08;
    uint8_t field_10;
    uint8_t reserved_11;
    uint32_t interval;
    uint8_t reserved_16[8];
} beacon_interval_command;

_Static_assert(sizeof(beacon_interval_command) == 24, "command size");
_Static_assert(offsetof(beacon_interval_command, handler) == 4, "handler offset");
_Static_assert(offsetof(beacon_interval_command, field_08) == 8, "field_08 offset");
_Static_assert(offsetof(beacon_interval_command, field_10) == 10, "field_10 offset");
_Static_assert(offsetof(beacon_interval_command, interval) == 12, "interval offset");

int esp_wifi_set_beacon_interval(uint32_t interval)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic.init_state <= 1)
        return 0x3002;

    if (interval - 100u > 0xe9fcu)
        return 0x102;

    const struct wifi_nvs *nvs = wifi_nvs_get();
    if (nvs != NULL) {
        uint16_t saved_interval;
        memcpy(&saved_interval, &nvs->bcn_interval, sizeof(saved_interval));
        if (saved_interval == interval)
            return 0;
    }

    void *(*zalloc)(size_t) =
        (void *(*)(size_t))g_osi_funcs_p[372 / 4];
    beacon_interval_command *cmd = zalloc(sizeof(*cmd));
    if (cmd == NULL)
        return 0x101;

    cmd->opcode = 60;
    cmd->field_08 = 0;
    cmd->field_10 = 0;
    cmd->interval = interval;
    cmd->handler = wifi_mesh_set_beacon_interval_progress;

    return ieee80211_ioctl(cmd);
}
