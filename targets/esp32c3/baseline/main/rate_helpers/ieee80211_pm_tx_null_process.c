/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

/* g_ic as 4-aligned bytes: retail .bss.g_ic is 4-aligned. */
extern uint8_t pm_null_ic[] __asm__("g_ic") __attribute__((aligned(4)));
extern void wifi_log(int, int, int, const char *, ...);
extern int pm_is_sending_keep_alive(void);
extern void *ieee80211_encap_null_data(uint32_t, uint32_t, uint32_t);
extern void *ieee80211_encap_keep_alive_data(uint32_t);
extern int ppTxPkt(void *, uint32_t);

static inline __attribute__((always_inline)) uint32_t load_u32(const void *addr)
{
    uint32_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(addr, sizeof(value)), sizeof(value));
    return value;
}

int ieee80211_pm_tx_null_process(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    void *packet = NULL;

    if (pm_is_sending_keep_alive() != 0) {
        const uint8_t *context =
            (const uint8_t *)(uintptr_t)load_u32(pm_null_ic + offsetof(struct ieee80211com, sta_vif));

        if (context == NULL) {
            wifi_log(1, 8, 4, "pm tx null stop: sta not start");
            return 0;
        }

        const uint8_t *node =
            (const uint8_t *)(uintptr_t)load_u32(context + offsetof(struct net80211_vap, bss));

        /* Keep-alive data instead of a null: the AP asked for protected
           keep-alive frames, the link is protected and no key exchange is
           in progress. */
        if (node != NULL &&
            node[offsetof(struct net80211_node, max_idle_protected_keepalive)] != 0 &&
            (load_u32(context + offsetof(struct net80211_vap, flags)) & NET80211_VAP_F_PRIVACY) != 0 &&
            node[offsetof(struct net80211_node, security_protocol)] == 0) {
            packet = ieee80211_encap_keep_alive_data(arg0);
        }
    }

    if (packet == NULL) {
        packet = ieee80211_encap_null_data(arg0, arg1, arg2);
        if (packet == NULL)
            return 0;
    }

    void *descriptor =
        (void *)(uintptr_t)load_u32((const uint8_t *)packet +
                                    offsetof(struct net80211_ebuf, txdesc));
    /* TX descriptor word 0 bit 5: not identified (pp-typed leaves it unnamed) */
    uint32_t flags = load_u32(descriptor) | 0x20u;
    memcpy(descriptor, &flags, sizeof flags);

    return ppTxPkt(packet, 1u) == 0;
}
