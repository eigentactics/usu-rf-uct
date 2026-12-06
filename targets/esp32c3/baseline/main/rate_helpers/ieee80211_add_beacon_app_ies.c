/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/output.h"

typedef uint8_t *app_ie_ptr_t __attribute__((__may_alias__));
typedef uint16_t app_ie_len_t __attribute__((__may_alias__));

uint8_t *ieee80211_add_beacon_app_ies(uint8_t *dst, uint8_t *ctx)
{
    app_ie_ptr_t *slot = (app_ie_ptr_t *)(ctx + (offsetof(struct ieee80211com, appie_ext) + 0 * sizeof(void *)));   /* set_appie type 11, WIFI_APPIE_RAM_BEACON */
    uint8_t *ie = *slot;

    if (ie != NULL) {
        uint16_t len = *(const app_ie_len_t *)ie;
        memcpy(dst, ie + 2, len);

        /* The copy may change the slot or the length it points to. */
        ie = *slot;
        dst += *(const app_ie_len_t *)ie;
    }

    return dst;
}
