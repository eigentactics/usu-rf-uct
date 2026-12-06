/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern uint8_t set_nonmesh_ic[] __asm__("g_ic");

int esp_wifi_set_non_mesh_connections(uint8_t connections)
{
    uint8_t *context;
    memcpy(&context,
           set_nonmesh_ic + offsetof(struct ieee80211com, ap_vif),
           sizeof context);

    if (context != 0) {
        uint8_t *config;
        memcpy(&config, context + offsetof(struct net80211_vap, nodes),
               sizeof config);

        if (config != 0)
            config[offsetof(struct net80211_node, non_mesh_connections)] =
                connections;
    }

    return 0;
}
