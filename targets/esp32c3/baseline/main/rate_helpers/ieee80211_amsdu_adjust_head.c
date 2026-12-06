/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/output.h"

/* g_ic as an unsized byte view (the declaration this body was built with). */
extern uint8_t amsdu_ic[] __asm__("g_ic");

#define EB(f)  offsetof(struct net80211_ebuf, f)
#define LLD(f) offsetof(struct net80211_lldesc, f)
#define ETH(f) offsetof(struct net80211_ether_header, f)
/* The A-MSDU subframe header (DA, SA, length: an Ethernet header layout),
   then the LLC/SNAP header. */
#define SUBFRAME_LLC sizeof(struct net80211_ether_header)
extern uint32_t roundup2(uint32_t, uint32_t);

/* Keep the three copies as external calls, even with builtins enabled. */
extern void *amsdu_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t amsdu_u16 __attribute__((__may_alias__));
typedef uint32_t amsdu_u32 __attribute__((__may_alias__));

void ieee80211_amsdu_adjust_head(uint8_t *head, uint8_t *buf)
{
    uint8_t saved[14];
    volatile uint8_t *out = head;
    uintptr_t desc = *(volatile amsdu_u32 *)(buf + EB(desc));
    const volatile uint8_t *frame =
        (const volatile uint8_t *)(uintptr_t)
        *(volatile amsdu_u32 *)(desc + LLD(buf));
    uint16_t original_len = *(volatile amsdu_u16 *)(buf + EB(len));

    amsdu_memcpy(saved, (const void *)frame, sizeof saved);
    uint8_t type_hi = frame[ETH(type) + 1];
    uint8_t type_lo = frame[ETH(type)];

    out[SUBFRAME_LLC + 1] = NET80211_LLC_DSAP_SNAP;
    out[SUBFRAME_LLC + 0] = NET80211_LLC_DSAP_SNAP;
    out[SUBFRAME_LLC + 2] = NET80211_LLC_CTRL_UI;

    /* A mesh frame: its SNAP OUI is the ESP-WIFI-MESH one */
    int special = *(volatile amsdu_u32 *)(amsdu_ic + offsetof(struct ieee80211com, mesh_enabled)) != 0
        && (*(volatile amsdu_u32 *)(buf + EB(flags)) & NET80211_EBUF_F_MESH) != 0;

    out[SUBFRAME_LLC + 6] = type_lo;
    out[SUBFRAME_LLC + 4] = special ? 0xfe : 0;
    out[SUBFRAME_LLC + 5] = special ? 0x34 : 0;
    out[SUBFRAME_LLC + 7] = type_hi;
    out[SUBFRAME_LLC + 3] = special ? 0x18 : 0;

    amsdu_memcpy(head + ETH(dst), saved + ETH(dst), 6);
    amsdu_memcpy(head + ETH(src), saved + ETH(src), 6);

    /* Subframe length (big-endian): the MSDU minus DA/SA, plus LLC/SNAP;
       original_len - 6 = (original_len - 14) + 8. */
    uint16_t subframe_len = (uint16_t)(original_len - 6);
    out[ETH(type)] = (uint8_t)(subframe_len >> 8);

    desc = *(volatile amsdu_u32 *)(buf + EB(desc));
    volatile amsdu_u16 *len = (volatile amsdu_u16 *)(buf + EB(len));
    uint16_t current_len = *len;

    out[ETH(type) + 1] = (uint8_t)subframe_len;

    volatile amsdu_u32 *data_addr = (volatile amsdu_u32 *)(desc + LLD(buf));
    uint32_t current_addr = *data_addr;
    uint16_t adjusted_len = (uint16_t)(current_len + NET80211_LLC_SNAP_LEN);
    *data_addr = current_addr - NET80211_LLC_SNAP_LEN;
    *len = adjusted_len;
    *len = (uint16_t)roundup2(adjusted_len, 4);
}
