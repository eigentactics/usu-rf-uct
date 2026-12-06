/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"

extern void **g_osi_funcs_p;
extern void *s_csa_timer_bss;
extern void wifi_log(int, int, int, const char *, ...);

static void *load_pointer(const void *address)
{
    void *value;
    memcpy(&value, address, sizeof value);
    return value;
}

static void store_pointer(void *address, void *value)
{
    memcpy(address, &value, sizeof value);
}

void cnx_remove_rc_except(uint8_t *keep)
{
    enum {
        RC_ALLOCATION_OFFSET = 824,
        RC_SIZE = 1008,
        OSI_FREE_SLOT = 176 / 4
    };

    wifi_log(1, 4, 4, "remove all except %02x:%02x:%02x:%02x:%02x:%02x from rc list",
             (unsigned)keep[4], (unsigned)keep[5], (unsigned)keep[6],
             (unsigned)keep[7], (unsigned)keep[8], (unsigned)keep[9]);

    void *timer_bss = s_csa_timer_bss;
    if (timer_bss != NULL && timer_bss != keep)
        s_csa_timer_bss = NULL;

    for (uint8_t i = 0;
         i < NET80211_CNX_BYTES[NET80211_CNX_OFFSET(rc_count)]; ++i) {
        uint8_t *slot = NET80211_CNX_BYTES + NET80211_CNX_OFFSET(rc) + 4u * i;
        uint8_t *entry = load_pointer(slot);

        if (entry == keep)
            continue;

        void *allocation = load_pointer(entry + RC_ALLOCATION_OFFSET);
        if (allocation != NULL) {
            void (*free_fn)(void *) =
                (void (*)(void *))g_osi_funcs_p[OSI_FREE_SLOT];
            free_fn(allocation);
        }

        memset(load_pointer(slot), 0, RC_SIZE);
        store_pointer(slot, NULL);
    }

    NET80211_CNX_BYTES[NET80211_CNX_OFFSET(rc_count)] = 1;
    store_pointer(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(rc), keep);
}
