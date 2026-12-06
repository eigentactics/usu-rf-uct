/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"
#include "net80211/action.h"
#include "net80211/ht.h"
#include "net80211/ic.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ampdu_rx_stop(struct net80211_node *, uint8_t);
extern int ampdu_rx_start(struct net80211_node *, uint16_t, uint16_t, uint8_t);
extern int ieee80211_send_action(struct net80211_node *, uint32_t, uint32_t,
                                 void *);
extern int __ctzsi2(unsigned int);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load_word(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static inline uint8_t *load_pointer(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load_word(p);
}

static inline uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((unsigned)p[0] | ((unsigned)p[1] << 8));
}

int ht_recv_action_ba_addba_request(struct net80211_node *node,
                                   const uint8_t *arg1,
                                   const uint8_t *action,
                                   const uint8_t *arg3)
{
    const uint32_t config = (uint32_t)g_wifi_menuconfig.rx_ba_win;
    uint16_t response[5];
    uint16_t status = 1;

    (void)arg1;
    (void)arg3;

    if (node == 0) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_ht.c", 2952u);
        for (;;) {
        }
    }

    const uint16_t params = load_le16(action + 3);
    const unsigned tid = (params >> 2) & 15u;
    if (tid & 8u)
        return 0;

    const uint8_t *rx_slot = (const uint8_t *)node +
        offsetof(struct net80211_node, rx_ampdu) + sizeof(node->rx_ampdu[0]) * tid;
    uint8_t *rx = load_pointer(rx_slot);
    if (rx != 0 &&
        (load_word(rx + offsetof(struct ieee80211_rx_ampdu, rxa_flags)) &
         IEEE80211_AGGR_XCHGPEND) != 0)
        return 0;

    const uint16_t seq = load_le16(action + 7);
    const uint8_t token = action[2];
    response[0] = token;

    if ((load_word((const uint8_t *)node->vap +
                   offsetof(struct net80211_vap, flags_ht)) &
         IEEE80211_FHT_AMPDU_RX) != 0) {
        int result = ampdu_rx_start(node, params, seq, token);

        if (result == 1 &&
            load_pointer((const uint8_t *)&node->vap) ==
                load_pointer((const uint8_t *)&g_ic +
                             offsetof(struct ieee80211com, sta_vif)) &&
            tid == 0) {
            uint16_t active = *(const alias_u16 *)(
                (const uint8_t *)node +
                offsetof(struct net80211_node, rx_ampdu_active));

            while (active != 0) {
                const unsigned other_tid = (unsigned)__ctzsi2(active);
                if (other_tid == 0) {
                    active = (uint16_t)(active & ~1u);
                    continue;
                }

                uint16_t delba[3];
                ampdu_rx_stop(node, (uint8_t)other_tid);
                delba[0] = (uint16_t)other_tid;
                delba[1] = 0;
                delba[2] = 1;
                (void)ieee80211_send_action(
                    node, IEEE80211_ACTION_CAT_BLOCK_ACK,
                    IEEE80211_ACTION_BA_DELBA, delba);
                break;
            }

            result = ampdu_rx_start(node, params, seq, token);
        }

        if (result != 1)
            status = 0;
    }

    rx = load_pointer(rx_slot);
    response[1] = status;
    if (rx != 0)
        rx[offsetof(struct ieee80211_rx_ampdu, rxa_status)] =
            (uint8_t)status;

    const unsigned limit = (uint8_t)config;
    unsigned window = params >> 6;
    if (window == 0 || window > limit)
        window = limit;

    response[2] = (uint16_t)((window << 6) | (tid << 2) | 2u);
    response[3] = 0;
    response[4] = 0;
    (void)ieee80211_send_action(node, IEEE80211_ACTION_CAT_BLOCK_ACK,
                                IEEE80211_ACTION_BA_ADDBA_RESPONSE, response);
    return 0;
}
