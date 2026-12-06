/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/funcs.h"
#include "net80211/ic.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_create_sta(void);
extern void wifi_destroy_sta(void);

/* The RV32 table stores native function pointers at these byte offsets. */
typedef int (*softap_create_fn)(void);
typedef void (*softap_destroy_fn)(void);
typedef softap_create_fn softap_create_slot __attribute__((__may_alias__));
typedef softap_destroy_fn softap_destroy_slot __attribute__((__may_alias__));

#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

int wifi_mode_set(uint32_t mode)
{
    int rc;

    switch (mode) {
    case 0: {
        wifi_log(1, 1, 3, "mode : null");
        wifi_destroy_sta();
        softap_destroy_fn destroy =
            (softap_destroy_fn)net80211_funcs->wifi_destroy_softap;
        if (destroy)
            destroy();
        return 0;
    }

    case 1: {
        rc = wifi_create_sta();
        if (rc != 0)
            return rc;
        softap_destroy_fn destroy =
            (softap_destroy_fn)net80211_funcs->wifi_destroy_softap;
        if (destroy)
            destroy();
        wifi_log(1, 1, 3, "mode : sta (%02x:%02x:%02x:%02x:%02x:%02x)",
                 MAC_ARGS(g_ic.sta_mac));
        return 0;
    }

    case 3:
        rc = wifi_create_sta();
        if (rc != 0)
            return rc;
        /* fall through */
    case 2: {
        softap_create_fn create =
            (softap_create_fn)net80211_funcs->wifi_create_softap;
        if (!create)
            return 258;
        rc = create();
        if (rc != 0)
            return rc;

        if (mode == 2) {
            wifi_destroy_sta();
            wifi_log(1, 1, 3, "mode : softAP (%02x:%02x:%02x:%02x:%02x:%02x)",
                     MAC_ARGS(g_ic.ap_mac));
        } else {
            wifi_log(1, 1, 3,
                     "mode : sta (%02x:%02x:%02x:%02x:%02x:%02x)"
                     " + softAP (%02x:%02x:%02x:%02x:%02x:%02x)",
                     MAC_ARGS(g_ic.sta_mac), MAC_ARGS(g_ic.ap_mac));
        }
        return 0;
    }

    default:
        return 258;
    }
}

#undef MAC_ARGS
