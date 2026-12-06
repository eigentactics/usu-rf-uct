/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/chm.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void *g_wifi_global_lock;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_event_post(int, const void *, uint32_t);

/* Same layout as ESP-IDF wifi_event_home_channel_change_t. */
struct home_channel_event {
    uint8_t old_primary;
    uint8_t reserved0[3];
    uint32_t old_secondary;
    uint8_t new_primary;
    uint8_t reserved1[3];
    uint32_t new_secondary;
};

_Static_assert(offsetof(struct home_channel_event, old_secondary) == 4,
               "Unexpected old secondary offset");
_Static_assert(offsetof(struct home_channel_event, new_primary) == 8,
               "Unexpected new primary offset");
_Static_assert(offsetof(struct home_channel_event, new_secondary) == 12,
               "Unexpected new secondary offset");
_Static_assert(sizeof(struct home_channel_event) == 16,
               "Unexpected event size");

void chm_set_home_channel(const uint8_t *channel)
{
    if (channel == NULL) {
        wifi_log(1u, 0x800u, 1u, "%s %d\n", "wl_chm.c", 662);
        for (;;) {
        }
    }

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

    struct chm_state *chm = g_chm;
    const volatile uint8_t *input = channel;
    uint8_t new_primary = input[0];
    uint8_t new_secondary = input[1];
    uint8_t old_primary = chm->home_chan[0];
    uint8_t old_secondary = chm->home_chan[1];

    chm->home_chan[0] = new_primary;
    chm->home_chan[1] = new_secondary;

    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);

    if (new_primary != old_primary || new_secondary != old_secondary) {
        struct home_channel_event event;

        /* The original leaves bytes 1–3 and 9–11 unwritten. */
        event.new_primary = input[0];
        uint8_t posted_secondary = input[1];
        event.old_primary = old_primary;
        event.new_secondary = posted_secondary;
        event.old_secondary = old_secondary;

        wifi_event_post(NET80211_WIFI_EVENT_HOME_CHANNEL_CHANGE, &event, sizeof event);
        g_ic.beacon_update_pending = 1;
    }
}
