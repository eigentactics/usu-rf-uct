/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/scan.h"

extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern int wifi_init_completed(void);
extern void free_bss_info(void *);

typedef void (*lock_fn)(void *);

static inline uint8_t *load_ptr(const uint8_t *address)
{
    uint8_t *value;
    __builtin_memcpy(&value, address, sizeof value);
    return value;
}

static inline void store_ptr(uint8_t *address, uint8_t *value)
{
    __builtin_memcpy(address, &value, sizeof value);
}

static inline void store_u32(uint8_t *address, uint32_t value)
{
    __builtin_memcpy(address, &value, sizeof value);
}

int esp_wifi_scan_get_cur_ap_record(uint32_t type, void *record, void *extra)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic.init_state <= 1)
        return 0x3002;

    ((lock_fn)g_osi_funcs_p[84 / 4])(g_wifi_global_lock);

    uint8_t *head = (uint8_t *)&g_ic.scan_ap_list.first;
    struct net80211_scan_bss *node = (struct net80211_scan_bss *)load_ptr(head);
    if (node == NULL) {
        ((lock_fn)g_osi_funcs_p[88 / 4])(g_wifi_global_lock);
        return -1;
    }

    uint8_t *next = (uint8_t *)load_ptr((const uint8_t *)&node->next);
    store_ptr(head, next);
    if (next == NULL)
        store_ptr((uint8_t *)&g_ic.scan_ap_list.last, head);

    if (record != NULL) {
        struct wifi_ap_record *out = record;
        memset(out, 0, sizeof *out);
        memcpy(out->ssid, node->ssid, node->ssid_len);
        memcpy(out->bssid, node->bssid, sizeof out->bssid);
        out->primary = node->primary;
        store_u32((uint8_t *)&out->second, node->second);
        *(uint8_t *)&out->rssi = *(const uint8_t *)&node->rssi;
        store_u32((uint8_t *)&out->authmode, node->authmode);
    }

    if (extra != NULL) {
        uint8_t *out = extra;
        switch (type) {
        case 1:
        case 9:
        case 16:
        case 24: {
            const uint8_t *src = load_ptr((const uint8_t *)&node->mesh_ie);
            if (src == NULL)
                break;

            size_t size = (type == 1 || type == 9) ? 58 : 62;
            memcpy(out, src, size);

            if (type == 9 || type == 24) {
                src = load_ptr((const uint8_t *)&node->mesh_assoc_ie);
                if (src != NULL)
                    memcpy(out + size, src, 13);
            }
            break;
        }
        case 8: {
            const uint8_t *src = load_ptr((const uint8_t *)&node->mesh_assoc_ie);
            if (src != NULL)
                memcpy(out, src, 13);
            break;
        }
        default:
            break;
        }
    }

    free_bss_info(node);
    ((lock_fn)g_osi_funcs_p[88 / 4])(g_wifi_global_lock);
    return 0;
}
