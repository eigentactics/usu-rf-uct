/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/node.h"
#include "net80211/vap.h"
#include "net80211/output.h"
#include "pp/esf_buf.h"

extern void wifi_log(int, int, int, const char *, ...);

/* Keep the address copies as external calls to memcpy. */
extern void *send_setup_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint8_t *alias_ptr __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

void ieee80211_send_setup(struct net80211_node *node,
                         struct net80211_ebuf *buffer,
                         uint8_t frame_control, uint32_t seq_index,
                         const uint8_t *src, const uint8_t *dst,
                         const uint8_t *bssid)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *buffer_bytes = (uint8_t *)buffer;
    uint8_t *descriptor = *(const alias_ptr *)(
        buffer_bytes + offsetof(struct net80211_ebuf, desc));
    uint8_t *header = *(const alias_ptr *)(
        descriptor + offsetof(struct net80211_lldesc, buf));

    if (node == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_output.c", 1397);
        for (;;) {
        }
    }

    uint8_t *interface = *(const alias_ptr *)(
        node_bytes + offsetof(struct net80211_node, vap));
    if (interface == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_output.c", 1398);
        for (;;) {
        }
    }

    header[offsetof(struct net80211_frame, fc0)] = frame_control;
    if ((frame_control & IEEE80211_FC0_TYPE_MASK) != IEEE80211_FC0_TYPE_DATA) {
        header[offsetof(struct net80211_frame, fc1)] = IEEE80211_FC1_DIR_NODS;
        send_setup_memcpy(header + offsetof(struct net80211_frame, addr1),
                          dst, 6);
        send_setup_memcpy(header + offsetof(struct net80211_frame, addr2),
                          src, 6);
        send_setup_memcpy(header + offsetof(struct net80211_frame, addr3),
                          bssid, 6);
    } else {
        uint32_t mode = *(const alias_u32 *)(
            interface + offsetof(struct net80211_vap, iface));
        if (mode == NET80211_IFACE_STA) {
            header[offsetof(struct net80211_frame, fc1)] =
                IEEE80211_FC1_DIR_TODS;
            send_setup_memcpy(header + offsetof(struct net80211_frame, addr1),
                              bssid, 6);
            send_setup_memcpy(header + offsetof(struct net80211_frame, addr2),
                              src, 6);
            send_setup_memcpy(header + offsetof(struct net80211_frame, addr3),
                              dst, 6);
        } else if (mode == NET80211_IFACE_AP) {
            header[offsetof(struct net80211_frame, fc1)] =
                IEEE80211_FC1_DIR_FROMDS;
            send_setup_memcpy(header + offsetof(struct net80211_frame, addr1),
                              dst, 6);
            send_setup_memcpy(header + offsetof(struct net80211_frame, addr2),
                              bssid, 6);
            send_setup_memcpy(header + offsetof(struct net80211_frame, addr3),
                              src, 6);
        }
    }

    *(alias_u16 *)(header + offsetof(struct net80211_frame, duration)) = 0;
    alias_u16 *counter =
        (alias_u16 *)((uintptr_t)node + (seq_index << 1) +
                      offsetof(struct net80211_node, txseqs));
    uint16_t sequence = *counter;
    *counter = (uint16_t)(sequence + 1u);
    *(alias_u16 *)(header + offsetof(struct net80211_frame, seq_ctrl)) =
        (uint16_t)((uint32_t)sequence << IEEE80211_SEQ_SEQ_SHIFT);

    /* group addressed: no ACK expected */
    if ((dst[0] & 1u) != 0) {
        uint8_t *flags = *(const alias_ptr *)(
            buffer_bytes + offsetof(struct net80211_ebuf, txdesc));
        *(alias_u32 *)(flags + offsetof(struct net80211_txdesc, flags)) |=
            ESF_TXDESC_NO_ACK_MASK;
    }
}
