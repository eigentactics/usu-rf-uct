/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "core/wifi_menuconfig.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"

extern uint8_t cnx_bss_init_ic_bytes[] __asm__("g_ic");
extern uint8_t *cnx_bss_init_nvs_bytes __asm__("g_wifi_nvs");
extern void **g_osi_funcs_p;
extern uint16_t s_sta_last_start_txseq;

extern void wifi_log(int, int, int, const char *, ...);

typedef uint32_t (*osi_random_fn)(void);

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u16(uint8_t *p, uint16_t value)
{
    memcpy(p, &value, sizeof value);
}

void cnx_bss_init(uint8_t *bss, uint8_t *owner)
{
    if (bss == NULL) {
        wifi_log(1, 4, 1, "cnx_bss_init: null bss");
        return;
    }

    memset(bss, 0, sizeof(struct net80211_node));
    memcpy(bss + offsetof(struct net80211_node, vap), &owner, sizeof owner);

    for (unsigned i = 0; i < IEEE80211_RX_SEQ_SIZE; ++i) {
        uint16_t seq = 0;
        if (g_wifi_menuconfig.privacy_enhancements != 0 &&
            load_u32(cnx_bss_init_ic_bytes +
                     offsetof(struct ieee80211com, mesh_enabled)) == 0) {
            osi_random_fn rand16 = (osi_random_fn)g_osi_funcs_p[188 / 4];
            seq = (uint16_t)rand16();
        }

        store_u16(bss + offsetof(struct net80211_node, txseqs) + 2 * i, seq);
        store_u16(bss + offsetof(struct net80211_node, rxseqs) + 2 * i,
                  UINT16_C(0xfff0));
        bss[offsetof(struct net80211_node, rxseq_reset) + i] = 1;
    }

    uint16_t previous = s_sta_last_start_txseq;
    uint16_t next_saved = 0;
    uint16_t seq;
    if (previous == 0) {
        osi_random_fn rand32 = (osi_random_fn)g_osi_funcs_p[324 / 4];
        seq = (uint16_t)(rand32() & 0x0fffu);
        next_saved = seq;
    } else {
        seq = (uint16_t)((previous + 0x0800u) & 0x0fffu);
    }

    store_u16(bss + offsetof(struct net80211_node, txseqs) +
                  2 * IEEE80211_NONQOS_TID,
              seq);
    const uint8_t *nvs = cnx_bss_init_nvs_bytes;
    s_sta_last_start_txseq = next_saved;
    bss[offsetof(struct net80211_node, bss_retry)] =
        nvs[offsetof(struct wifi_nvs, sta_bss_retry)];

    wifi_log(1, 4, 5, "updated connection retries to %d",
             (int)bss[offsetof(struct net80211_node, bss_retry)]);
}
