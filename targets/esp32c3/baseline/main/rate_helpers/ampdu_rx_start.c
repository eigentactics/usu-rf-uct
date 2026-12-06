/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "core/wifi_menuconfig.h"
#include "net80211/ht.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ampdu_rx_stop(uint8_t *, uint8_t);
extern int ampdu_alloc_rx_ba_index(uint8_t *);

#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))
#define RX_ADDR(rx, member) \
    ((rx) + offsetof(struct ieee80211_rx_ampdu, member))

static uint16_t load_u16(const void *src)
{
    uint16_t value;
    memcpy(&value, src, sizeof value);
    return value;
}

static uint32_t load_u32(const void *src)
{
    uint32_t value;
    memcpy(&value, src, sizeof value);
    return value;
}

static void store_u16(void *dst, uint16_t value)
{
    memcpy(dst, &value, sizeof value);
}

static void store_u32(void *dst, uint32_t value)
{
    memcpy(dst, &value, sizeof value);
}

static void store_ptr(void *dst, void *value)
{
    memcpy(dst, &value, sizeof value);
}

int ampdu_rx_start(uint8_t *node, uint16_t params, uint16_t seq_control,
                   uint8_t token)
{
    uint32_t config = load_u32(&g_wifi_menuconfig.rx_ba_win);

    if (node == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_ht.c", 1215);
        for (;;) {
        }
    }

    uint8_t tid = (uint8_t)((params >> 2) & 15u);
    ampdu_rx_stop(node, tid);

    uint8_t *iface;
    memcpy(&iface, NODE_ADDR(node, vap), sizeof iface);
    int ba_index = ampdu_alloc_rx_ba_index(iface);
    if (ba_index == -1)
        return 1;

    uint8_t *rx = g_osi_funcs_p->_wifi_zalloc(
        sizeof(struct ieee80211_rx_ampdu));
    if (rx == NULL) {
        wifi_log(1, 1024, 1, "rap mem fail tid=%d",
                 (unsigned)tid);
        return 1;
    }

    uint16_t capacity = (uint8_t)config;
    void *slots = g_osi_funcs_p->_wifi_zalloc(
        (size_t)capacity * sizeof(struct net80211_ebuf *));
    store_ptr(RX_ADDR(rx, rxa_eb), slots);
    if (slots == NULL) {
        g_osi_funcs_p->_free(rx);
        wifi_log(1, 1024, 1, "rxa_eb mem fail tid=%d",
                 (unsigned)tid);
        return 1;
    }

    store_ptr(NODE_ADDR(node, rx_ampdu) + sizeof(void *) * tid, rx);
    store_u32(RX_ADDR(rx, rxa_ba_index), (uint32_t)ba_index);

    uint16_t requested = (uint16_t)(params >> 6);
    uint16_t window = requested != 0 && requested < capacity
                          ? requested
                          : capacity;
    store_u16(RX_ADDR(rx, rxa_wnd), window);

    uint32_t flags = load_u32(RX_ADDR(rx, rxa_flags));
    *RX_ADDR(rx, rxa_token) = token;
    store_u32(RX_ADDR(rx, rxa_flags), flags | IEEE80211_AGGR_XCHGPEND);

    uint16_t active_tids = load_u16(NODE_ADDR(node, rx_ampdu_active));
    uint16_t start_seq = (uint16_t)(seq_control >> 4);
    store_u16(RX_ADDR(rx, rxa_start), start_seq);
    store_u16(RX_ADDR(rx, rxa_seqstart), start_seq);
    store_u16(NODE_ADDR(node, rx_ampdu_active),
              (uint16_t)(active_tids | (1u << tid)));

    return 0;
}

#undef RX_ADDR
#undef NODE_ADDR
