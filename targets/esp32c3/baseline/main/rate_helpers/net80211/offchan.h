/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Off-channel operations (wl_offchan.o): remain-on-channel (ROC) and
 * off-channel action frame TX.
 *
 * Requests arrive as ESP-IDF v6.1.1 wifi_roc_req_t / wifi_action_tx_req_t
 * (components/esp_wifi/include/esp_wifi_types_generic.h); the layouts below
 * mirror them under net80211-local names because the standalone verifiers
 * compile without the IDF include path. Completion is reported through
 * wifi_event_roc_done_t / wifi_event_action_tx_status_t, mirrored likewise.
 *
 * g_offchan_ctx (28 bytes, .bss.g_offchan_ctx, 4-byte aligned) holds the one
 * operation in flight. Its offsets are pinned by the assertions below.
 */
#ifndef NET80211_OFFCHAN_H
#define NET80211_OFFCHAN_H

#include <stddef.h>
#include <stdint.h>

/* wifi_roc_t */
enum offchan_roc_type {
    OFFCHAN_ROC_CANCEL = 0,
    OFFCHAN_ROC_REQ = 1,
    OFFCHAN_ROC_CONNECTING_REQ = 2,
};

/* wifi_action_tx_t */
enum offchan_tx_type {
    OFFCHAN_TX_CANCEL = 0,
    OFFCHAN_TX_REQ = 1,
    OFFCHAN_TX_CONNECTING_REQ = 2,
};

/* wifi_action_tx_status_type_t */
enum offchan_tx_status {
    OFFCHAN_TX_STATUS_DONE = 0,
    OFFCHAN_TX_STATUS_FAILED = 1,
    OFFCHAN_TX_STATUS_DURATION_COMPLETED = 2,
    OFFCHAN_TX_STATUS_OP_CANCELLED = 3,
};

/* Trigger passed to offchan_roc_req()/offchan_action_tx_req(), kept in g_offchan_ctx.trigger. */
#define OFFCHAN_TRIGGER_ESPNOW 1     /* offchan_txop_start() builds an ESP-NOW vendor action frame */
#define OFFCHAN_TRIGGER_FTM    2     /* roc_op_start() runs ftm_initiator_offchan_negotiate_sess() */

/* wifi_roc_req_t */
struct offchan_roc_req {
    uint32_t ifx;                    /* +0x0: wifi_interface_t */
    uint32_t type;                   /* +0x4: enum offchan_roc_type */
    uint8_t channel;                 /* +0x8 */
    uint8_t reserved_09[3];
    uint32_t sec_channel;            /* +0xc: wifi_second_chan_t */
    uint32_t wait_time_ms;           /* +0x10 */
    void *rx_cb;                     /* +0x14: wifi_action_rx_cb_t */
    uint8_t op_id;                   /* +0x18: filled in by offchan_roc_req() */
    uint8_t reserved_19[3];
    void *done_cb;                   /* +0x1c: wifi_action_roc_done_cb_t */
    uint8_t allow_broadcast;         /* +0x20: bool */
    uint8_t reserved_21[3];
};

/* wifi_action_tx_req_t */
struct offchan_action_tx_req {
    uint32_t ifx;                    /* +0x0: wifi_interface_t */
    uint8_t dest_mac[6];             /* +0x4 */
    uint8_t reserved_0a[2];
    uint32_t type;                   /* +0xc: enum offchan_tx_type */
    uint8_t channel;                 /* +0x10 */
    uint8_t reserved_11[3];
    uint32_t sec_channel;            /* +0x14: wifi_second_chan_t */
    uint32_t wait_time_ms;           /* +0x18 */
    uint8_t no_ack;                  /* +0x1c: bool */
    uint8_t reserved_1d[3];
    void *rx_cb;                     /* +0x20: wifi_action_rx_cb_t */
    uint8_t op_id;                   /* +0x24: filled in by offchan_action_tx_req() */
    uint8_t bssid[6];                /* +0x25: A3; all zeroes means broadcast */
    uint8_t reserved_2b;
    uint32_t data_len;               /* +0x2c */
    uint8_t data[];                  /* +0x30 */
};

/* wifi_event_roc_done_t (WIFI_EVENT_ROC_DONE) */
struct offchan_roc_done_event {
    uint32_t context;                /* +0x0: the request's rx_cb */
    uint32_t status;                 /* +0x4: wifi_roc_done_status_t: 0 done, 1 failed or cancelled */
    uint8_t op_id;                   /* +0x8 */
    uint8_t channel;                 /* +0x9 */
    uint8_t reserved_0a[2];
};

/* wifi_event_action_tx_status_t (WIFI_EVENT_ACTION_TX_STATUS) */
struct offchan_tx_status_event {
    uint32_t ifx;                    /* +0x0: wifi_interface_t */
    uint32_t context;                /* +0x4: the request's rx_cb */
    uint32_t status;                 /* +0x8: wifi_action_tx_status_type_t */
    uint8_t op_id;                   /* +0xc */
    uint8_t channel;                 /* +0xd */
    uint8_t reserved_0e[2];
};

/* 16-byte session that offchan_roc_req() hands to roc_sess_handler(). */
struct offchan_roc_session {
    uint8_t channel;                 /* +0x0 */
    uint8_t reserved_01[3];
    uint32_t wait_time_ms;           /* +0x4 */
    void *rx_cb;                     /* +0x8: passed to chm_start_op() as the op argument */
    uint32_t sec_channel;            /* +0xc */
};

/* 16-byte session that offchan_action_tx_req() hands to offchan_action_tx_sess_handler(). */
struct offchan_tx_session {
    struct offchan_action_tx_req *req; /* +0x0: private copy (header + data), freed by offchan_txop_end() */
    uint8_t channel;                 /* +0x4 */
    uint8_t reserved_05[3];
    uint32_t wait_time_ms;           /* +0x8 */
    uint32_t sec_channel;            /* +0xc */
};

struct offchan_ctx {
    uint8_t tx_in_progress;          /* +0x0: offchan_tx_in_progress(); set by offchan_action_tx_sess_handler() */
    uint8_t roc_in_progress;         /* +0x1: offchan_roc_in_progress(); set by roc_sess_handler() */
    uint8_t channel;                 /* +0x2: target primary channel, reported in completion events */
    uint8_t reserved_03;
    void *context;                   /* +0x4: the request's rx_cb; offchan_recv_action() calls it, events report it */
    uint32_t ifx;                    /* +0x8: wifi_interface_t of the request */
    uint8_t op_id;                   /* +0xc */
    uint8_t reserved_0d[3];
    void *done_cb;                   /* +0x10: ROC: wifi_action_roc_done_cb_t; replaces the ROC_DONE event */
    uint32_t sec_channel;            /* +0x14 */
    uint8_t trigger;                 /* +0x18: OFFCHAN_TRIGGER_*; offchan_trigger_in_progress() */
    uint8_t allow_broadcast;         /* +0x19: ROC; wifi_set_rx_policy() opens the BSSID filter when set */
    uint8_t saved_rx_policy;         /* +0x1a: wifi_set_rx_policy() saves the old policy here, roc_op_end() restores it */
    uint8_t on_channel;              /* +0x1b: already on the target channel at request time; skips pm_on_channel() */
};

_Static_assert(offsetof(struct offchan_roc_req, channel) == 0x8, "channel");
_Static_assert(offsetof(struct offchan_roc_req, sec_channel) == 0xc, "sec_channel");
_Static_assert(offsetof(struct offchan_roc_req, wait_time_ms) == 0x10, "wait_time_ms");
_Static_assert(offsetof(struct offchan_roc_req, rx_cb) == 0x14, "rx_cb");
_Static_assert(offsetof(struct offchan_roc_req, op_id) == 0x18, "op_id");
_Static_assert(offsetof(struct offchan_roc_req, done_cb) == 0x1c, "done_cb");
_Static_assert(offsetof(struct offchan_roc_req, allow_broadcast) == 0x20, "allow_broadcast");
_Static_assert(sizeof(struct offchan_roc_req) == 36, "wifi_roc_req_t");
_Static_assert(offsetof(struct offchan_action_tx_req, type) == 0xc, "type");
_Static_assert(offsetof(struct offchan_action_tx_req, channel) == 0x10, "channel");
_Static_assert(offsetof(struct offchan_action_tx_req, sec_channel) == 0x14, "sec_channel");
_Static_assert(offsetof(struct offchan_action_tx_req, wait_time_ms) == 0x18, "wait_time_ms");
_Static_assert(offsetof(struct offchan_action_tx_req, no_ack) == 0x1c, "no_ack");
_Static_assert(offsetof(struct offchan_action_tx_req, rx_cb) == 0x20, "rx_cb");
_Static_assert(offsetof(struct offchan_action_tx_req, op_id) == 0x24, "op_id");
_Static_assert(offsetof(struct offchan_action_tx_req, bssid) == 0x25, "bssid");
_Static_assert(offsetof(struct offchan_action_tx_req, data_len) == 0x2c, "data_len");
_Static_assert(sizeof(struct offchan_action_tx_req) == 48, "wifi_action_tx_req_t header");
_Static_assert(sizeof(struct offchan_roc_done_event) == 12, "wifi_event_roc_done_t");
_Static_assert(sizeof(struct offchan_tx_status_event) == 16, "wifi_event_action_tx_status_t");
_Static_assert(sizeof(struct offchan_roc_session) == 16, "ROC session is a 16-byte zalloc");
_Static_assert(sizeof(struct offchan_tx_session) == 16, "TX session is a 16-byte zalloc");
_Static_assert(offsetof(struct offchan_ctx, context) == 0x4, "context");
_Static_assert(offsetof(struct offchan_ctx, ifx) == 0x8, "ifx");
_Static_assert(offsetof(struct offchan_ctx, op_id) == 0xc, "op_id");
_Static_assert(offsetof(struct offchan_ctx, done_cb) == 0x10, "done_cb");
_Static_assert(offsetof(struct offchan_ctx, sec_channel) == 0x14, "sec_channel");
_Static_assert(offsetof(struct offchan_ctx, trigger) == 0x18, "trigger");
_Static_assert(offsetof(struct offchan_ctx, on_channel) == 0x1b, "on_channel");
_Static_assert(sizeof(struct offchan_ctx) == 28, "retail .bss.g_offchan_ctx size");

extern struct offchan_ctx g_offchan_ctx;
extern uint8_t g_offchan_current_op_id;     /* last op_id handed out */
extern uint32_t g_offchan_packet_lifetime;  /* action TX wait_time_ms */

#endif
