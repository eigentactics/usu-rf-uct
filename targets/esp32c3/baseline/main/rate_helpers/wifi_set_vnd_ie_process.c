/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"
#include "net80211/vnd_ie.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);

#define WLAN_EID_VENDOR_SPECIFIC 221
#define WIFI_VND_IE_TYPE_BEACON  0

/*
 * Request (esp_wifi_set_vendor_ie): arg.bytes[0] enable, [1] the
 * wifi_vendor_ie_type_t, [2] the wifi_vendor_ie_id_t, arg2 the element.
 */
int wifi_set_vnd_ie_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    const uint8_t enable = req->arg.bytes[0];
    const uint8_t type = req->arg.bytes[1];
    const uint8_t index = req->arg.bytes[2];
    const uint8_t *ie = req->arg2.cptr;
    struct net80211_vnd_ie **slot;

    if (type > 4 || index > 1)
        return ESP_ERR_INVALID_ARG;

    if (enable && (ie == NULL || ie[0] != WLAN_EID_VENDOR_SPECIFIC || ie[1] <= 3))
        return ESP_ERR_INVALID_ARG;

    slot = (struct net80211_vnd_ie **)&g_ic.vnd_ie[type][index];

    if (enable) {
        struct net80211_vnd_ie *entry;
        size_t length;

        if (*slot != NULL) {
            wifi_log(1, 2, 1, "the vendor ie has been setted, clear it before setting again");
            return ESP_ERR_INVALID_ARG;
        }

        entry = g_osi_funcs_p->_wifi_malloc(sizeof *entry);
        *slot = entry;
        if (entry == NULL)
            return ESP_ERR_INVALID_ARG;

        entry->type = type;
        length = (size_t)ie[1] + 2;
        entry->ie = g_osi_funcs_p->_wifi_malloc(length);

        entry = *slot;
        if (entry->ie == NULL) {
            g_osi_funcs_p->_free(entry);
            *slot = NULL;
            return ESP_ERR_NO_MEM;
        }

        memcpy(entry->ie, ie, length);
        (*slot)->len = (uint16_t)length;
    } else {
        struct net80211_vnd_ie *entry = *slot;

        if (entry == NULL)
            return 0;

        if (entry->ie != NULL)
            g_osi_funcs_p->_free(entry->ie);

        g_osi_funcs_p->_free(*slot);
        *slot = NULL;
    }

    if (type == WIFI_VND_IE_TYPE_BEACON)
        g_ic.beacon_update_pending = 1;

    return 0;
}
