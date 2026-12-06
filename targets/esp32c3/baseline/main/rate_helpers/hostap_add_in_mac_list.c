/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/hostap.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern int hostap_query_mac_in_list(const uint8_t *, uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Keep the external memcpy call even when compiling with builtins enabled. */
extern void *mac_list_copy(void *, const void *, size_t) __asm__("memcpy");

#define HOSTAP_DEAUTH_LIST_MAX 32

int hostap_add_in_mac_list(const uint8_t *mac, uint32_t type)
{
    static struct hostap_mac_list *const lists[4] = {
        &g_deauth_mac_list,
        &g_sa_query_mac_list,
        &g_auth_mac_list,
        &g_assoc_mac_list
    };

    if (mac == NULL) {
        wifi_log(1, 2, 1, "addr is NULL");
        return ESP_ERR_INVALID_ARG;
    }

    if (type == HOSTAP_MAC_LIST_DEAUTH &&
        (int32_t)g_deauth_mac_list.count >= HOSTAP_DEAUTH_LIST_MAX)
        return ESP_ERR_NO_MEM;

    if (hostap_query_mac_in_list(mac, type) != 0) {
        wifi_log(1, 2, 4, "addr already exists in list %d",
                 (unsigned)type);
        return ESP_FAIL;
    }

    if (mac_list_lock == NULL)
        return ESP_FAIL;

    struct hostap_mac_info *entry = g_osi_funcs_p->_wifi_zalloc(sizeof *entry);
    if (entry == NULL) {
        wifi_log(1, 2, 1, "malloc  fail");
        return ESP_ERR_NO_MEM;
    }

    mac_list_copy(entry->mac, mac, 6);

    /* The original checks the type after allocation and does not free here. */
    if (type > HOSTAP_MAC_LIST_ASSOC)
        return ESP_ERR_INVALID_ARG;

    struct hostap_mac_list *list = lists[type];
    (void)g_osi_funcs_p->_mutex_lock(mac_list_lock);

    struct hostap_mac_info **tailp = list->last;
    entry->next = NULL;
    *tailp = entry;
    uint32_t count = list->count;
    list->last = &entry->next;
    list->count = count + 1u;

    (void)g_osi_funcs_p->_mutex_unlock(mac_list_lock);
    return ESP_OK;
}
