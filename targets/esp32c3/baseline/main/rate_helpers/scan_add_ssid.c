/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * scan_add_ssid.isra.0 (ieee80211_scan.o): allocate a scan result for a new
 * BSS, fill it, and link it into g_ic.scan_ap_list in descending RSSI order.
 *
 * Retail ABI (the .isra clone as scan_parse_beacon calls it):
 *   a0 frame, a1 parsed-IE record, a2 RSSI, a3 RX halfword, a4 RX flag,
 *   a5 FTM-responder capability bit. a2..a4 are passed to scan_add_ssid_do
 *   unchanged, so they are register-width here (callers pass an int8_t
 *   RSSI, an int16_t halfword and 0/1 flags).
 *
 * With max_scan_ap_num set and scannum already at the limit, the tail (the
 * weakest entry, possibly the new one) is unlinked and freed and scannum is
 * left unchanged. The queue is edited under g_wifi_global_lock; free_bss_info
 * runs with the lock held.
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/input.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"

extern uint8_t *scan_add_ssid_nvs __asm__("g_wifi_nvs");
extern void *g_wifi_global_lock;
extern uint32_t g_mesh_init_ps_type;

extern void free_bss_info(struct net80211_scan_bss *bss);
extern int scan_parse_owe_opclass_chan(const uint8_t *ie, uint8_t *opclass, uint8_t *channel);
extern void scan_add_owe_channel(uint8_t channel);
extern void scan_add_ssid_do(struct net80211_scan_bss *e, const uint8_t *frame, const uint8_t *parsed, int rssi,
                             int rx_info, uint32_t rx_flag);

enum {
    MESH_IE_COPY = 62,
    MESH_ASSOC_COPY = 13,
};

#define PARSED_MESH NET80211_PROFILE_OFFSET(mesh_ie)
#define PARSED_MESH_ASSOC NET80211_PROFILE_OFFSET(mesh_ie_104)
#define PARSED_MESH_PS NET80211_PROFILE_OFFSET(mesh_ie_108)
#define PARSED_112 NET80211_PROFILE_OFFSET(vendor_0734fe18)
#define PARSED_OWE NET80211_PROFILE_OFFSET(owe_transition_ie)

static inline const uint8_t *element(const uint8_t *parsed, unsigned offset)
{
    const uint8_t *ie;
    memcpy(&ie, parsed + offset, sizeof ie);
    return ie;
}

static void link_by_rssi(struct net80211_scan_bss *e)
{
    struct net80211_scan_bss *head = g_ic.scan_ap_list.first;
    struct net80211_scan_bss *prev = NULL;
    struct net80211_scan_bss *cur = head;
    /* Existing entries with the same RSSI stay in front of the new one. */
    while (cur != NULL && cur->rssi >= e->rssi) {
        prev = cur;
        cur = cur->next;
    }
    if (prev == NULL) {
        e->next = head;
        if (head == NULL)
            g_ic.scan_ap_list.last = (void **)e;
        g_ic.scan_ap_list.first = e;
    } else {
        struct net80211_scan_bss *next = prev->next;
        e->next = next;
        if (next == NULL)
            g_ic.scan_ap_list.last = (void **)e;
        prev->next = e;
    }
}

static void evict_or_count(void)
{
    uint8_t limit = g_scan->max_scan_ap_num;
    uint16_t count = scannum;
    struct net80211_scan_bss *head = g_ic.scan_ap_list.first;
    struct net80211_scan_bss *tail = (struct net80211_scan_bss *)g_ic.scan_ap_list.last;
    if (limit == 0 || count < limit || head == NULL || tail == NULL) {
        scannum = count + 1;
        return;
    }
    if (head == tail) {
        g_ic.scan_ap_list.first = head->next;
        if (head->next == NULL)
            g_ic.scan_ap_list.last = &g_ic.scan_ap_list.first;
    } else {
        struct net80211_scan_bss *prev = head;
        while (prev->next != tail)
            prev = prev->next;
        prev->next = tail->next;
        if (tail->next == NULL)
            g_ic.scan_ap_list.last = (void **)prev;
    }
    free_bss_info(tail);
}

void scan_add_ssid(const uint8_t *frame, const uint8_t *parsed, int rssi, int rx_info, uint32_t rx_flag,
                   uint32_t ftm_responder)
{
    struct net80211_scan_bss *e = g_osi_funcs_p->_wifi_zalloc(sizeof *e);
    if (e == NULL)
        return;
    e->mesh_ie = NULL;
    e->mesh_assoc_ie = NULL;

    const uint8_t *mesh = element(parsed, PARSED_MESH);
    if (g_ic.mesh_enabled && mesh != NULL) {
        uint32_t ps_type = g_mesh_init_ps_type;
        /* Keep the mesh element only when its power-save flag matches ours. */
        if ((element(parsed, PARSED_MESH_PS) != NULL) == (ps_type != 0)) {
            e->mesh_ie = g_osi_funcs_p->_wifi_zalloc(MESH_IE_COPY);
            if (e->mesh_ie == NULL) {
                free_bss_info(e);
                return;
            }
            memcpy(e->mesh_ie, element(parsed, PARSED_MESH), MESH_IE_COPY);
            if (element(parsed, PARSED_MESH_ASSOC) != NULL) {
                e->mesh_assoc_ie = g_osi_funcs_p->_wifi_zalloc(MESH_ASSOC_COPY);
                if (e->mesh_assoc_ie != NULL)
                    memcpy(e->mesh_assoc_ie, element(parsed, PARSED_MESH_ASSOC), MESH_ASSOC_COPY);
            }
        }
    }

    const uint8_t *owe = element(parsed, PARSED_OWE);
    if (scan_add_ssid_nvs[offsetof(struct wifi_nvs, sta_owe)] && owe != NULL) {
        uint8_t opclass = 0, channel = 0;
        if (!scan_parse_owe_opclass_chan(owe, &opclass, &channel)) {
            /* Retail frees only the entry here: mesh copies made above are leaked. */
            g_osi_funcs_p->_free(e);
            return;
        }
        e->owe_opclass = opclass;
        e->owe_channel = channel;
        if (channel != 0)
            scan_add_owe_channel(channel);
    }

    e->parsed_112 = parsed[PARSED_112];
    e->ftm_responder = ftm_responder;
    scan_add_ssid_do(e, frame, parsed, rssi, rx_info, rx_flag);

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    link_by_rssi(e);
    evict_or_count();
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
}
