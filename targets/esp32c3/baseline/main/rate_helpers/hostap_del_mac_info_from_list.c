/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/hostap.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void free_mac_info(void *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Keep the comparison an external call even with compiler builtins enabled. */
extern int retail_memcmp(const void *, const void *, size_t) __asm__("memcmp");

int hostap_del_mac_info_from_list(const uint8_t *mac, uint32_t type)
{
    static struct hostap_mac_list *const lists[] = {
        &g_deauth_mac_list,
        &g_sa_query_mac_list,
        &g_auth_mac_list,
        &g_assoc_mac_list
    };

    if (mac == NULL) {
        wifi_log(1, 2, 1, "arg is NULL");
        return ESP_ERR_INVALID_ARG;
    }

    void *lock = mac_list_lock;
    if (lock == NULL)
        return ESP_FAIL;
    if (type > HOSTAP_MAC_LIST_ASSOC)
        return ESP_ERR_INVALID_ARG;

    struct hostap_mac_list *list = lists[type];
    g_osi_funcs_p->_mutex_lock(lock);

    uint32_t count = list->count;
    struct hostap_mac_info *first = list->first;
    uint8_t skipped = 0;

    for (struct hostap_mac_info *entry = first; entry != NULL; entry = entry->next) {
        if (retail_memcmp(entry->mac, mac, 6) != 0) {
            skipped = (uint8_t)(skipped + 1);
            continue;
        }

        if (entry == first) {
            struct hostap_mac_info *next = first->next;
            list->first = next;
            if (next == NULL)
                list->last = &list->first;
        } else {
            struct hostap_mac_info *prev = first;
            while (prev->next != entry)
                prev = prev->next;

            struct hostap_mac_info *next = entry->next;
            prev->next = next;
            if (next == NULL)
                list->last = &prev->next;
        }

        list->count = count - 1;
        free_mac_info(entry);
        break;
    }

    g_osi_funcs_p->_mutex_unlock(mac_list_lock);

    if (skipped == (uint8_t)count) {
        wifi_log(1, 2, 4, "addr is not exist in list %d",
                 (unsigned)type);
        return ESP_ERR_NOT_FOUND;
    }

    return ESP_OK;
}
