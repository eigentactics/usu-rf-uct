/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"

extern uint32_t g_offchan_packet_lifetime;
extern uint32_t pm_get_null_max_tx_time(uint32_t, uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load_word(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

/* The lifetime of a probe request: 120 TU, in microseconds. */
#define PP_PROBE_REQ_LIFETIME_US (120u << 10)

/*
 * Store the transmit lifetime of `packet` (microseconds) at `out`: the
 * lmacConfMib MSDU lifetime for its class, or, for a frame with
 * LMAC_TXDESC_TX_DISCARD or bit 5 set, a per-type one. The accessors keep
 * this body's original access shapes.
 */
uint32_t ppProcessLifeTime(uint32_t packet, uint32_t unused, uint32_t out)
{
    (void)unused;

    uintptr_t meta = load_word((uintptr_t)packet + offsetof(struct esf_buf, txdesc));
    uint32_t flags = load_word(meta + offsetof(struct esf_txdesc, word0));
    uint32_t lifetime =
        load_word((uintptr_t)&lmacConfMib +
                  ((flags & LMAC_TXDESC_AMPDU)
                       ? offsetof(struct lmac_conf_mib, msdu_lifetime[0])
                       : offsetof(struct lmac_conf_mib, msdu_lifetime[1]))) << 10;
    uint32_t result = packet;

    if (flags & (LMAC_TXDESC_TX_DISCARD | 0x00000020u)) {
        uintptr_t buffer = load_word((uintptr_t)packet + offsetof(struct esf_buf, desc));
        uintptr_t header = load_word(buffer + offsetof(struct pp_lldesc, buf));
        if (flags & ESF_TXDESC_PREFIXED)
            header += sizeof(struct pp_tx_prefix);

        uint32_t fc = *(const volatile uint8_t *)(header + offsetof(struct net80211_frame, fc0));
        uint32_t type = fc & IEEE80211_FC0_TYPE_MASK;

        if (type == IEEE80211_FC0_TYPE_DATA) {
            /* The frame's Power Management bit (frame control byte 1 bit 4). */
            uint32_t pm = (*(const volatile uint8_t *)(header + offsetof(struct net80211_frame, fc1)) >> 4) & 1u;
            uint32_t arg = load_word(meta + offsetof(struct esf_txdesc, timestamp));
            result = pm_get_null_max_tx_time(pm, arg);
            lifetime = result;
        } else if (type == IEEE80211_FC0_TYPE_MGT &&
                   (fc & IEEE80211_FC0_SUBTYPE_MASK) == IEEE80211_FC0_SUBTYPE_PROBE_REQ) {
            lifetime = PP_PROBE_REQ_LIFETIME_US;
        } else if (type == IEEE80211_FC0_TYPE_MGT &&
                   (fc & IEEE80211_FC0_SUBTYPE_MASK) == IEEE80211_FC0_SUBTYPE_ACTION) {
            uint32_t offchan = load_word((uintptr_t)&g_offchan_packet_lifetime);
            if (offchan != 0u)
                lifetime = offchan << 10;
        } else {
            wifi_log(6u, 0x800u, 1u, "%s %u\n", "pp.c", 0x1281u);
            for (;;) {
            }
        }
    }

    *(volatile alias_u32 *)(uintptr_t)out = lifetime;
    return result;
}
