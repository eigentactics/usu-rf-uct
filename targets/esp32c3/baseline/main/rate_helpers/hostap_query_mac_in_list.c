/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/hostap.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int hostap_query_mac_in_list(const uint8_t *mac, uint32_t list_type)
{
    static struct hostap_mac_list *const lists[] = {
        &g_deauth_mac_list,
        &g_sa_query_mac_list,
        &g_auth_mac_list,
        &g_assoc_mac_list
    };

    if (mac == NULL) {
        wifi_log(1, 2, 1, "arg is NULL");
        return 0;
    }

    void *lock = mac_list_lock;
    if (lock == NULL || list_type > HOSTAP_MAC_LIST_ASSOC)
        return 0;

    const struct hostap_mac_list *list = lists[list_type];
    g_osi_funcs_p->_mutex_lock(lock);

    int found = 0;
    for (const struct hostap_mac_info *entry = list->first; entry != NULL; entry = entry->next) {
        /* Preserve the external comparison call. */
        int (*volatile compare)(const void *, const void *, size_t) = memcmp;
        if (compare(entry->mac, mac, 6) == 0) {
            found = 1;
            break;
        }
    }

    g_osi_funcs_p->_mutex_unlock(mac_list_lock);
    return found;
}
