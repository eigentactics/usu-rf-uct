/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"
#include "net80211/frame.h"
#include "net80211/output.h"

#define NULLDATA_LEN sizeof(struct net80211_frame)

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern struct net80211_ebuf *ieee80211_getmgtframe(
    uint8_t **, uint32_t, uint32_t);
extern const uint8_t *ic_get_addr(uint32_t);
extern void ieee80211_send_setup(void *, void *, uint8_t, uint32_t,
                                const uint8_t *, const uint8_t *,
                                const uint8_t *);
extern void ieee80211_set_tx_desc(void *, void *, uint32_t, uint32_t,
                                 uint32_t);
extern int chm_is_at_home_channel(void);
extern int ic_tx_pkt(struct net80211_ebuf *);

/* Use the external memset symbol even when compiling with builtins enabled. */
extern void *nulldata_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t alias_word __attribute__((__may_alias__));

static inline uint32_t load_word(const void *p)
{
    return *(const volatile alias_word *)p;
}

static inline void store_word(void *p, uint32_t value)
{
    *(volatile alias_word *)p = value;
}

int ieee80211_send_nulldata(uint8_t *ni)
{
    uint8_t *payload = NULL;
    uint8_t mac[6];
    uint32_t node_addr;

    if (ni == NULL || (node_addr = load_word(ni)) == 0) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_output.c", 1791);
        for (;;) {
        }
    }

    wifi_get_macaddr(load_word((const uint8_t *)&g_ic +
                               offsetof(struct ieee80211com, sta_vif)) !=
                     node_addr, mac);

    struct net80211_ebuf *frame = ieee80211_getmgtframe(&payload, NULLDATA_LEN, 0);
    if (frame == NULL) {
        wifi_log(1, 64, 2, "m f null\n");
        return 1;
    }

    uint8_t *frame_bytes = (uint8_t *)frame;
    uint8_t *desc = (uint8_t *)(uintptr_t)load_word(
        frame_bytes + offsetof(struct net80211_ebuf, desc));
    uint8_t *header = (uint8_t *)(uintptr_t)load_word(
        desc + offsetof(struct net80211_lldesc, buf));
    nulldata_memset(header, 0, NULLDATA_LEN);

    desc = (uint8_t *)(uintptr_t)load_word(
        frame_bytes + offsetof(struct net80211_ebuf, desc));
    /* hdr_len = 24, len = 0 */
    store_word(frame_bytes + offsetof(struct net80211_ebuf, lens), NULLDATA_LEN);
    store_word(desc, load_word(desc) | LLDESC_OWNER);
    store_word(desc, load_word(desc) | LLDESC_EOF);
    store_word(desc, load_word(desc) & ~LLDESC_SOSF);
    store_word(desc, (load_word(desc) & ~LLDESC_LENGTH_M) |
                     (NULLDATA_LEN << LLDESC_LENGTH_S));

    const uint8_t *addr = ic_get_addr(1);
    const uint8_t *vap = (const uint8_t *)(uintptr_t)node_addr;
    ieee80211_send_setup(ni, frame,
                         IEEE80211_FC0_TYPE_DATA | IEEE80211_FC0_SUBTYPE_NULL,
                         IEEE80211_NONQOS_TID, addr,
                         vap + offsetof(struct net80211_vap, bssid), mac);
    ieee80211_set_tx_desc(ni, frame, 7, 8, 0);
    header[offsetof(struct net80211_frame, fc1)] &= (uint8_t)~IEEE80211_FC1_PWR_MGT;

    if (chm_is_at_home_channel())
        return ic_tx_pkt(frame);

    void *tail_slot = (void *)(uintptr_t)load_word(
        (const uint8_t *)&g_ic + offsetof(struct ieee80211com, pending_tx_tail));
    store_word(frame_bytes + offsetof(struct net80211_ebuf, next), 0);
    store_word(tail_slot, (uint32_t)(uintptr_t)frame);
    store_word((uint8_t *)&g_ic + offsetof(struct ieee80211com, pending_tx_tail),
               (uint32_t)(uintptr_t)(frame_bytes +
                                     offsetof(struct net80211_ebuf, next)));
    return 0;
}
