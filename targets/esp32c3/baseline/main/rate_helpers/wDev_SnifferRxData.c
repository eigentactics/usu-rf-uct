/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/wdev.h"

extern uint32_t wdev_csi_len_align(void *);
extern void wdev_csi_rx_process(void *, uint32_t, uint32_t, uint32_t,
                                uint32_t, uint32_t);

/* The call site tests the value returned by pp_post in a0. */
extern int pp_post_result(uint32_t, uint32_t) __asm__("pp_post");

/* Keep the explicit memcpy calls, including the fixed-size copies. */
extern void *rx_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t rx_word __attribute__((__may_alias__));
typedef uint16_t rx_half __attribute__((__may_alias__));

static inline uint32_t rx_load_word(const void *p)
{
    return *(const volatile rx_word *)p;
}

static inline uint16_t rx_load_half(const void *p)
{
    return *(const volatile rx_half *)p;
}

static inline void rx_store_word(void *p, uint32_t value)
{
    *(volatile rx_word *)p = value;
}

static inline uint8_t *rx_load_ptr(const void *p)
{
    return (uint8_t *)(uintptr_t)rx_load_word(p);
}

static inline uint32_t rx_desc_len(const uint8_t *desc)
{
    return (rx_load_word(desc + offsetof(struct pp_lldesc, ctrl)) >>
            PP_LLDESC_LENGTH_SHIFT) & UINT32_C(0xfff);
}

/* wifi_promiscuous_pkt_type_t (esp_wifi_types_generic.h). */
enum {
    PROMIS_PKT_MGMT = 0,
    PROMIS_PKT_CTRL = 1,
    PROMIS_PKT_DATA = 2,
    PROMIS_PKT_MISC = 3,
};

/* The rx_ctrl head ahead of the last word, the whole rx_ctrl. */
#define RX_CTRL_HEAD offsetof(struct wdev_rx_ctrl, sig_len_state)
#define RX_CTRL_SIZE sizeof(struct wdev_rx_ctrl)
#define RX_CTRL_LAST (RX_CTRL_SIZE - RX_CTRL_HEAD)

void wDev_SnifferRxData(void *last_desc, uint32_t block_count,
                       uint32_t status, uint32_t unused)
{
    uint8_t *head = rx_load_ptr(&wDevCtrl.rx_head);
    uint8_t *first_buffer = rx_load_ptr(head + offsetof(struct pp_lldesc, buf));
    uint8_t *last = last_desc;
    uint32_t csi_len;
    uint32_t packet_len;
    uint32_t packet_type;
    uint32_t filter;
    uint8_t *message;
    uint8_t *packet;

    (void)unused;

    if (status == 64)
        return;

    if ((status & UINT32_C(0xf8)) == 120) {
        csi_len = 0;
        packet_len = RX_CTRL_SIZE;
        packet_type = PROMIS_PKT_MISC;
        filter = WDEV_PROMIS_FILTER_MISC;
    } else {
        uint8_t *desc = head;
        uint16_t total = 0;
        uint32_t frame_class;

        csi_len = (uint16_t)wdev_csi_len_align(first_buffer);
        /* Frame control type and version bits. */
        frame_class = rx_load_half(first_buffer + csi_len + RX_CTRL_SIZE) & 15u;

        while (desc != last) {
            total = (uint16_t)(total + rx_desc_len(desc));
            desc = rx_load_ptr(desc + offsetof(struct pp_lldesc, next));
        }
        packet_len = (uint16_t)(total - csi_len + rx_desc_len(last));

        if (frame_class == 0) {
            packet_type = PROMIS_PKT_MGMT;
            filter = WDEV_PROMIS_FILTER_MGMT;
        } else if (frame_class == 4) {
            packet_type = PROMIS_PKT_CTRL;
            filter = WDEV_PROMIS_FILTER_CTRL;
        } else {
            packet_type = PROMIS_PKT_DATA;
            filter = WDEV_PROMIS_FILTER_DATA | WDEV_PROMIS_FILTER_DATA_MPDU;
        }
    }

    if ((rx_load_word(&wDevCtrl.promis_filter) & filter) == 0)
        return;

    message = g_osi_funcs_p->_wifi_malloc(8);
    if (message == NULL)
        return;

    packet = g_osi_funcs_p->_wifi_malloc(packet_len);
    if (packet == NULL) {
        g_osi_funcs_p->_free(message);
        return;
    }

    if ((status & UINT32_C(0xf8)) == 120) {
        rx_copy(packet, first_buffer, RX_CTRL_HEAD);
        rx_copy(packet + RX_CTRL_HEAD, first_buffer + RX_CTRL_HEAD, RX_CTRL_LAST);
    } else {
        if (block_count <= 1) {
            uint8_t *desc;
            uint32_t length;

            rx_copy(packet, first_buffer, RX_CTRL_HEAD);
            desc = rx_load_ptr(&wDevCtrl.rx_head);
            length = rx_desc_len(desc);
            rx_copy(packet + RX_CTRL_HEAD, first_buffer + csi_len + RX_CTRL_HEAD,
                    length - RX_CTRL_HEAD - csi_len);
        } else {
            uint8_t *desc = rx_load_ptr(&wDevCtrl.rx_head);
            uint8_t *out = packet;
            int first = 1;

            for (;;) {
                uint8_t *src = rx_load_ptr(desc + offsetof(struct pp_lldesc, buf));
                uint32_t length;

                if (desc == last) {
                    rx_copy(out, src, rx_desc_len(desc));
                    (void)rx_load_word(desc);
                    break;
                }

                if (first) {
                    rx_copy(out, src, RX_CTRL_HEAD);
                    length = rx_desc_len(desc);
                    src = rx_load_ptr(desc + offsetof(struct pp_lldesc, buf));
                    rx_copy(out + RX_CTRL_HEAD, src + csi_len + RX_CTRL_HEAD,
                            length - RX_CTRL_HEAD - csi_len);
                    out += rx_desc_len(desc) - csi_len;
                } else {
                    rx_copy(out, src, rx_desc_len(desc));
                    out += rx_desc_len(desc);
                }
                desc = rx_load_ptr(desc + offsetof(struct pp_lldesc, next));
                first = 0;
            }
        }

        if (csi_len != 0) {
            uint8_t *desc = rx_load_ptr(&wDevCtrl.rx_head);
            uint32_t length = rx_load_word(packet + offsetof(struct wdev_rx_ctrl, sig_len_state)) &
                              WDEV_RX_CTRL_SIG_LEN_MASK;
            uint8_t *src = rx_load_ptr(desc + offsetof(struct pp_lldesc, buf));

            wdev_csi_rx_process(src + RX_CTRL_HEAD, csi_len,
                                (uint32_t)(uintptr_t)packet,
                                (uint32_t)(uintptr_t)(packet + RX_CTRL_SIZE),
                                length, 0);
        }
    }

    /* The sniffer event: packet type and wifi_promiscuous_pkt_t. */
    rx_store_word(message, packet_type);
    rx_store_word(message + 4, (uint32_t)(uintptr_t)packet);

    if (pp_post_result(13, (uint32_t)(uintptr_t)message) == 1) {
        g_osi_funcs_p->_free(packet);
        g_osi_funcs_p->_free(message);
    }
}
