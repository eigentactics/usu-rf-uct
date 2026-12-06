/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"
#include "net80211/nvs.h"

/* Keep the unsized byte view used by the retail-like -Os schedule. */
extern uint8_t cnx_bss_alloc_cnx_bytes[] __asm__("g_cnxMgr");
extern uint8_t *cnx_bss_alloc_nvs_bytes __asm__("g_wifi_nvs");
#undef NET80211_CNX_BYTES
#define NET80211_CNX_BYTES cnx_bss_alloc_cnx_bytes

extern int cnx_cal_rc_util(void *);
extern int cnx_get_authtype_strength(uint8_t);
extern void cnx_remove_rc(void *);
extern void wifi_log(int, int, int, const char *, ...);

typedef uint32_t cnx_word_t __attribute__((__may_alias__));
typedef uint16_t cnx_halfword_t __attribute__((__may_alias__));

static inline uint32_t cnx_load_word(const uint8_t *p)
{
    return *(const cnx_word_t *)p;
}

static inline uint16_t cnx_load_halfword(const uint8_t *p)
{
    return *(const cnx_halfword_t *)p;
}

static inline uint32_t cnx_read_mac_timer(void)
{
    return *(volatile const uint32_t *)(uintptr_t)0x60035000u;
}

void *cnx_bss_alloc(const uint8_t *bssid, int rssi, uint8_t authmode)
{
    uint8_t *best = NET80211_CNX_BYTES + NET80211_CNX_OFFSET(bss_pool);
    uint8_t *slot;
    uint32_t now = cnx_read_mac_timer();
    uint32_t best_age =
        now - cnx_load_word(best +
                            offsetof(struct net80211_node, rx_timestamp));
    int best_util = INT32_MAX;

    for (unsigned i = 0; i < NET80211_CNX_BSS_SLOTS; ++i) {
        uint32_t age;

        slot = NET80211_CNX_BYTES + NET80211_CNX_OFFSET(bss_pool) +
               i * sizeof(struct net80211_node);
        now = cnx_read_mac_timer();
        age = now - cnx_load_word(
                        slot + offsetof(struct net80211_node, rx_timestamp));

        if (cnx_load_word(slot +
                          offsetof(struct net80211_node, macaddr)) == 0 &&
            cnx_load_halfword(slot +
                              offsetof(struct net80211_node, macaddr) + 4) == 0)
            goto selected;

        if (cnx_load_word(NET80211_CNX_BYTES +
                          NET80211_CNX_OFFSET(current_bss)) == (uintptr_t)slot)
            continue;

        if (age > NET80211_CNX_BSS_MAX_AGE_TICKS) {
            best_age = age;
            goto selected;
        }

        if (cnx_bss_alloc_nvs_bytes[
                offsetof(struct wifi_nvs, sta_sort_method)] != 0) {
            int strength = cnx_get_authtype_strength(
                slot[offsetof(struct net80211_node, authmode)]);
            int best_strength = cnx_get_authtype_strength(
                best[offsetof(struct net80211_node, authmode)]);

            if (strength >= best_strength)
                continue;
        } else {
            int util = cnx_cal_rc_util(slot);

            if (util >= best_util)
                continue;
            best_util = util;
        }

        best = slot;
        best_age = age;
    }

    slot = best;

selected:
    if (cnx_load_word(slot + offsetof(struct net80211_node, macaddr)) == 0 &&
        cnx_load_halfword(slot + offsetof(struct net80211_node, macaddr) + 4) ==
            0)
        return slot;

    if (best_age > NET80211_CNX_BSS_MAX_AGE_TICKS)
        goto evict;

    if ((int)(int8_t)slot[offsetof(struct net80211_node, report_rssi)] < rssi &&
        cnx_bss_alloc_nvs_bytes[
            offsetof(struct wifi_nvs, sta_sort_method)] == 0)
        goto evict;

    {
        int incoming_strength = cnx_get_authtype_strength(authmode);
        int slot_strength = cnx_get_authtype_strength(
            slot[offsetof(struct net80211_node, authmode)]);

        if (slot_strength < incoming_strength &&
            cnx_bss_alloc_nvs_bytes[
                offsetof(struct wifi_nvs, sta_sort_method)] != 0)
            goto evict;
    }

    {
        const uint8_t *nvs = cnx_bss_alloc_nvs_bytes;

        if (nvs[offsetof(struct wifi_nvs, bssid_set)] != 0 &&
            memcmp(nvs + offsetof(struct wifi_nvs, sta_bssid), bssid,
                   sizeof(((struct net80211_node *)0)->macaddr)) == 0)
            goto evict;
    }

    wifi_log(1, 4, 4, "Not found worse bss to replace");
    return NULL;

evict:
    cnx_remove_rc(slot);
    return slot;
}
