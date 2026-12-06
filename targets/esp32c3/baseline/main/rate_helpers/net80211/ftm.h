/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Fine Timing Measurement (802.11mc FTM) state used by libnet80211
 * ieee80211_ftm.o.
 *
 * The public types mirror ESP-IDF v6.1.1
 * components/esp_wifi/include/esp_wifi_types_generic.h (the reconstruction
 * sources are compiled without the ESP-IDF include path, so the layouts are
 * repeated here and pinned). The frame and element layouts are the IEEE
 * 802.11 FTM frame (Public Action 33) and Fine Timing Measurement Parameters
 * element (element ID 206). The two session blocks are private to the
 * library; their names come from the code noted beside each field, and
 * every named offset is pinned by the static assertions at the end.
 */
#ifndef NET80211_FTM_H
#define NET80211_FTM_H

#include <stddef.h>
#include <stdint.h>

struct net80211_node;

/* Public Action field values (category IEEE80211_ACTION_CAT_PUBLIC). */
#define IEEE80211_ACTION_PUBLIC_FTM_REQUEST 32u /* Fine Timing Measurement Request */
#define IEEE80211_ACTION_PUBLIC_FTM         33u /* Fine Timing Measurement */

/* Request mode passed to public_send_action_ftm_req() through ieee80211_send_action(). */
#define FTM_REQ_INITIAL 0u  /* trigger 1 with FTM Parameters */
#define FTM_REQ_TRIGGER 1u  /* trigger 1: start the next burst */
#define FTM_REQ_STOP    2u  /* trigger 0: end the session */

#define IEEE80211_ELEMID_FTM_PARAMS 206u  /* Fine Timing Measurement Parameters */
#define IEEE80211_FTM_PARAMS_LEN      9u

/*
 * Fine Timing Measurement Parameters element body (after ID and length).
 * The bit fields are kept as bytes; the masks below are the ones the retail
 * code applies.
 */
struct ieee80211_ftm_params {
    uint8_t status;          /* +0: status indication (bits 0-1), value (bits 2-6) */
    uint8_t burst;           /* +1: number of bursts exponent (bits 0-3), burst duration (bits 4-7) */
    uint8_t min_delta_ftm;   /* +2: minimum time between FTMs, 100 us units */
    uint8_t partial_tsf[2];  /* +3: partial TSF timer, unaligned LE16 */
    uint8_t asap;            /* +5: TSF no preference (bit 0), ASAP capable (bit 1), ASAP (bit 2), FTMs per burst (bits 3-7) */
    uint8_t format_bw;       /* +6: format and bandwidth (bits 2-7) */
    uint8_t burst_period[2]; /* +7: burst period, 100 ms units, unaligned LE16 */
};

#define FTM_STATUS_IND_MASK       0x03u
#define FTM_STATUS_IND_SUCCESSFUL 1u
#define FTM_STATUS_IND_INCAPABLE  2u
#define FTM_STATUS_IND_FAILED     3u
#define FTM_STATUS_VALUE_SHIFT    2
#define FTM_BURST_EXP_MASK        0x0fu
#define FTM_BURST_EXP_NO_PREF     15u
#define FTM_BURST_DUR_SHIFT       4
#define FTM_BURST_DUR_NO_PREF     15u
#define FTM_BURST_DUR_MASK        0xf0u
#define FTM_ASAP_CAPABLE          0x02u
#define FTM_ASAP                  0x04u
#define FTM_PER_BURST_SHIFT       3
#define FTM_PER_BURST_MASK        0xf8u
#define FTM_FORMAT_BW_SHIFT       2
#define FTM_FORMAT_HT_MIXED_20    8u   /* format/bandwidth codes sent by the initiator */
#define FTM_FORMAT_HT_MIXED_40    11u

/* wifi_ftm_initiator_cfg_t (esp_wifi_types_generic.h). */
struct ftm_initiator_cfg {
    uint8_t resp_mac[6];     /* +0 */
    uint8_t channel;         /* +6 */
    uint8_t frm_count;       /* +7 */
    uint16_t burst_period;   /* +8: 100 ms units */
};

/* wifi_ftm_report_entry_t (esp_wifi_types_generic.h), 48 bytes. */
struct ftm_report_entry {
    uint8_t dlog_token;      /* +0x00 */
    int8_t rssi;             /* +0x01 */
    uint32_t rtt;            /* +0x04: pSec */
    uint64_t t1;             /* +0x08 */
    uint64_t t2;             /* +0x10 */
    uint64_t t3;             /* +0x18 */
    uint64_t t4;             /* +0x20 */
    int16_t ppm;             /* +0x28 */
};

/* wifi_event_ftm_report_t (esp_wifi_types_generic.h), WIFI_EVENT_FTM_REPORT data. */
struct ftm_report_event {
    uint8_t peer_mac[6];     /* +0x00 */
    uint32_t status;         /* +0x08: wifi_ftm_status_t */
    uint32_t rtt_raw;        /* +0x0c: nSec */
    uint32_t rtt_est;        /* +0x10: nSec */
    uint32_t dist_est;       /* +0x14: cm */
    uint8_t ftm_report_num_entries; /* +0x18 */
};

/* wifi_ftm_status_t (esp_wifi_types_generic.h). */
enum ftm_status {
    FTM_STATUS_SUCCESS = 0,
    FTM_STATUS_UNSUPPORTED,
    FTM_STATUS_CONF_REJECTED,
    FTM_STATUS_NO_RESPONSE,
    FTM_STATUS_FAIL,
    FTM_STATUS_NO_VALID_MSMT,
    FTM_STATUS_USER_TERM,
};

/*
 * Initiator session, s_ftm_initiator: _wifi_zalloc(88) in
 * ftm_start_initiator_local(), freed by ftm_initiator_session_end/abort().
 */
enum ftm_initiator_state {
    FTM_INITIATOR_IDLE = 0,
    FTM_INITIATOR_NEGOTIATING = 1, /* FTM Request sent, ftm_req_expiry_timer armed */
    FTM_INITIATOR_RUNNING = 2,     /* ftm_initiator_process_resp() accepted the responder's parameters */
};

struct ftm_initiator_session {
    uint8_t asap;            /* +0x00: ASAP mode; from the responder's parameters, logged as "ASAP"/"non-ASAP" */
    uint8_t offchan;         /* +0x01: responder is off the home channel; the session runs through offchan_roc_req() */
    uint8_t channel;         /* +0x02: responder primary channel */
    uint8_t peer[6];         /* +0x03: responder address; the FTM Request's addr1, the report event's peer_mac */
    uint8_t reserved_09[3];
    struct net80211_node *ni; /* +0x0c: node the action frames are sent through (the STA broadcast node) */
    uint32_t state;          /* +0x10: enum ftm_initiator_state */
    uint32_t burst_period;   /* +0x14: 100 ms units ("Burst Period: %dmSec" / 100) */
    uint32_t burst_duration; /* +0x18: requested burst duration code */
    uint32_t burst_duration_us; /* +0x1c: ftm_burst_dur_to_usec() of the accepted code ("Burst Duration: %duSec") */
    uint32_t bursts_left;    /* +0x20: 1 << bursts exponent, one FTM Request trigger per burst */
    uint8_t request_count;   /* +0x24: FTM Requests sent while negotiating (abort after 3) */
    uint8_t ftm_count;       /* +0x25: FTM frames received */
    uint8_t first_token;     /* +0x26: dialog token of the first measurement */
    struct ieee80211_ftm_params resp_params; /* +0x27: copy of the responder's parameters */
    uint32_t msmt_count;     /* +0x30: report entries ("exceeds total count %d") */
    uint32_t rtt_raw;        /* +0x34: mean RTT in nSec from ftm_parse_data() (wifi_event_ftm_report_t.rtt_raw) */
    uint32_t bursts_exp;     /* +0x38: number of bursts exponent ("Bursts: %d" = 1 << it) */
    uint32_t ftms_per_burst; /* +0x3c: ("FTM's per burst: %d") */
    uint32_t start_delay_us; /* +0x40: non-ASAP start delay from the partial TSF */
    uint32_t tsf_offset_us;  /* +0x44: ASAP start offset from the partial TSF */
    uint8_t use_ht40;        /* +0x48: request HT40 format; selects the 40 MHz PHY compensation */
    uint8_t reserved_49[3];
    int32_t phy_comp;        /* +0x4c: ftm_get_phy_comp(); added to t3 */
    uint8_t report_count;    /* +0x50: measurements stored (ftm_report_num_entries) */
    uint8_t second_channel;  /* +0x51: secondary channel (wifi_second_chan_t) */
    uint8_t reserved_52[2];
    struct ftm_report_entry *report; /* +0x54: msmt_count entries ("Failed to allocate for FTM report!") */
};

/*
 * Responder session: _wifi_zalloc(128) in ftm_create_responder_session(),
 * kept in ftm_resp_ctx[] and found by peer address or cookie.
 */
#define FTM_RESP_MAX_SESSIONS 3

struct ftm_resp_session {
    uint8_t peer[6];         /* +0x00: initiator address, compared by ftm_get_resp_session_for_peer() */
    uint8_t reserved_06[2];
    uint32_t cookie;         /* +0x08: random id from ic_get_random(), the session timers' argument */
    struct net80211_node *ni; /* +0x0c: initiator node the FTM frames are sent to */
    uint32_t min_delta_us;   /* +0x10: time between FTMs of a burst, arms msmt_timer */
    uint32_t ftms_left;      /* +0x14: FTMs left in the current burst */
    uint32_t bursts_left;    /* +0x18: 1 << bursts_exp, decremented after each burst */
    uint32_t total_ftms;     /* +0x1c: bursts * ftms_per_burst */
    uint32_t ftms_per_burst; /* +0x20 */
    uint16_t burst_period;   /* +0x24: 100 ms units */
    uint8_t bursts_exp;      /* +0x26: number of bursts exponent */
    uint8_t reserved_27;
    uint32_t burst_duration; /* +0x28: burst duration code */
    uint8_t min_delta_ftm;   /* +0x2c: 100 us units, as sent in the parameters */
    uint8_t burst_slot;      /* +0x2d: one of bits 0-2, from ftm_resp_get_burst_slot() */
    uint8_t reserved_2e[2];
    uint64_t t1;             /* +0x30: pSec, TOD of the last FTM (ftm_record_t1t4_cb) */
    uint64_t t4;             /* +0x38: pSec, TOA of its ACK */
    int8_t rssi;             /* +0x40: RSSI of the last ACK */
    uint8_t dialog_token;    /* +0x41: dialog token of the last FTM */
    uint8_t follow_up_token; /* +0x42: token whose t1/t4 the next FTM carries */
    uint8_t asap;            /* +0x43: initiator asked for ASAP */
    uint32_t request_time;   /* +0x44: ni->rx_timestamp when the session is accepted (WIFI_MAC_CLOCK_REG time); ftm_set_t1t4_cb() ages the initial FTM with it */
    uint8_t initial_token;   /* +0x48: dialog token of the initial FTM */
    uint8_t format_bw;       /* +0x49: format and bandwidth sent in the parameters */
    uint8_t reserved_4a[2];
    uint8_t msmt_timer[20];  /* +0x4c: ETSTimer: ftm_send_msmt_pkt */
    uint8_t session_timer[20]; /* +0x60: ETSTimer: ftm_session_timeout */
    uint8_t use_ht40;        /* +0x74: HT40 format accepted; selects the 40 MHz PHY compensation */
    uint8_t reserved_75[3];
    int32_t phy_comp;        /* +0x78: ftm_get_phy_comp(); added to t1 */
    uint8_t reserved_7c[4];
};

/*
 * Argument of the FTM action sender, public_send_action_ftm_resp(), built
 * by ftm_send_initial_resp() and ieee80211_tx_ftm_msmt_process().
 */
struct ftm_resp_action_args {
    struct ftm_resp_session *session; /* +0x0: NULL for a refusal */
    uint8_t peer[6];         /* +0x4: addr1 when session is NULL */
    uint8_t include_params;  /* +0xa: add the FTM Parameters element */
    uint8_t include_tsf_sync; /* +0xb: add the FTM Synchronization Information element */
    uint8_t status;          /* +0xc: status indication of a refusal */
    uint8_t status_value;    /* +0xd: retry delay in seconds for FTM_STATUS_IND_FAILED */
    uint8_t reserved_e[2];
};

extern struct ftm_initiator_session *s_ftm_initiator;
extern struct ftm_resp_session *ftm_resp_ctx[FTM_RESP_MAX_SESSIONS];
extern struct ftm_report_entry *g_ftm_report_data;
extern uint8_t g_ftm_report_num_entries;
extern uint8_t ftmr_timer[20];            /* ETSTimer: ftm_send_request */
extern uint8_t ftm_req_expiry_timer[20];  /* ETSTimer: ftm_request_timeout */
extern int32_t g_t1_offset_psec;          /* ftm_responder_set_offset() */

_Static_assert(sizeof(struct ieee80211_ftm_params) == IEEE80211_FTM_PARAMS_LEN, "FTM parameters size");
_Static_assert(offsetof(struct ieee80211_ftm_params, partial_tsf) == 3, "FTM partial TSF");
_Static_assert(offsetof(struct ieee80211_ftm_params, asap) == 5, "FTM ASAP byte");
_Static_assert(offsetof(struct ieee80211_ftm_params, format_bw) == 6, "FTM format and bandwidth");
_Static_assert(offsetof(struct ieee80211_ftm_params, burst_period) == 7, "FTM burst period");

_Static_assert(offsetof(struct ftm_initiator_cfg, channel) == 6, "cfg channel");
_Static_assert(offsetof(struct ftm_initiator_cfg, frm_count) == 7, "cfg frm_count");
_Static_assert(offsetof(struct ftm_initiator_cfg, burst_period) == 8, "cfg burst_period");
_Static_assert(sizeof(struct ftm_initiator_cfg) == 10, "wifi_ftm_initiator_cfg_t size");

_Static_assert(offsetof(struct ftm_report_entry, rssi) == 0x01, "entry rssi");
_Static_assert(offsetof(struct ftm_report_entry, rtt) == 0x04, "entry rtt");
_Static_assert(offsetof(struct ftm_report_entry, t1) == 0x08, "entry t1");
_Static_assert(offsetof(struct ftm_report_entry, t2) == 0x10, "entry t2");
_Static_assert(offsetof(struct ftm_report_entry, t3) == 0x18, "entry t3");
_Static_assert(offsetof(struct ftm_report_entry, t4) == 0x20, "entry t4");
_Static_assert(offsetof(struct ftm_report_entry, ppm) == 0x28, "entry ppm");
_Static_assert(sizeof(struct ftm_report_entry) == 48, "wifi_ftm_report_entry_t size");

_Static_assert(offsetof(struct ftm_report_event, status) == 0x08, "event status");
_Static_assert(offsetof(struct ftm_report_event, rtt_raw) == 0x0c, "event rtt_raw");
_Static_assert(offsetof(struct ftm_report_event, rtt_est) == 0x10, "event rtt_est");
_Static_assert(offsetof(struct ftm_report_event, dist_est) == 0x14, "event dist_est");
_Static_assert(offsetof(struct ftm_report_event, ftm_report_num_entries) == 0x18, "event entries");
_Static_assert(sizeof(struct ftm_report_event) == 28, "wifi_event_ftm_report_t size");

_Static_assert(offsetof(struct ftm_initiator_session, offchan) == 0x01, "init offchan");
_Static_assert(offsetof(struct ftm_initiator_session, channel) == 0x02, "init channel");
_Static_assert(offsetof(struct ftm_initiator_session, peer) == 0x03, "init peer");
_Static_assert(offsetof(struct ftm_initiator_session, ni) == 0x0c, "init ni");
_Static_assert(offsetof(struct ftm_initiator_session, state) == 0x10, "init state");
_Static_assert(offsetof(struct ftm_initiator_session, burst_period) == 0x14, "init burst_period");
_Static_assert(offsetof(struct ftm_initiator_session, burst_duration) == 0x18, "init burst_duration");
_Static_assert(offsetof(struct ftm_initiator_session, burst_duration_us) == 0x1c, "init burst_duration_us");
_Static_assert(offsetof(struct ftm_initiator_session, bursts_left) == 0x20, "init bursts_left");
_Static_assert(offsetof(struct ftm_initiator_session, request_count) == 0x24, "init request_count");
_Static_assert(offsetof(struct ftm_initiator_session, ftm_count) == 0x25, "init ftm_count");
_Static_assert(offsetof(struct ftm_initiator_session, first_token) == 0x26, "init first_token");
_Static_assert(offsetof(struct ftm_initiator_session, resp_params) == 0x27, "init resp_params");
_Static_assert(offsetof(struct ftm_initiator_session, msmt_count) == 0x30, "init msmt_count");
_Static_assert(offsetof(struct ftm_initiator_session, rtt_raw) == 0x34, "init rtt_raw");
_Static_assert(offsetof(struct ftm_initiator_session, bursts_exp) == 0x38, "init bursts_exp");
_Static_assert(offsetof(struct ftm_initiator_session, ftms_per_burst) == 0x3c, "init ftms_per_burst");
_Static_assert(offsetof(struct ftm_initiator_session, start_delay_us) == 0x40, "init start_delay_us");
_Static_assert(offsetof(struct ftm_initiator_session, tsf_offset_us) == 0x44, "init tsf_offset_us");
_Static_assert(offsetof(struct ftm_initiator_session, use_ht40) == 0x48, "init use_ht40");
_Static_assert(offsetof(struct ftm_initiator_session, phy_comp) == 0x4c, "init phy_comp");
_Static_assert(offsetof(struct ftm_initiator_session, report_count) == 0x50, "init report_count");
_Static_assert(offsetof(struct ftm_initiator_session, second_channel) == 0x51, "init second_channel");
_Static_assert(offsetof(struct ftm_initiator_session, report) == 0x54, "init report");
_Static_assert(sizeof(struct ftm_initiator_session) == 88, "ftm_start_initiator_local() allocation");

_Static_assert(offsetof(struct ftm_resp_session, cookie) == 0x08, "resp cookie");
_Static_assert(offsetof(struct ftm_resp_session, ni) == 0x0c, "resp ni");
_Static_assert(offsetof(struct ftm_resp_session, min_delta_us) == 0x10, "resp min_delta_us");
_Static_assert(offsetof(struct ftm_resp_session, ftms_left) == 0x14, "resp ftms_left");
_Static_assert(offsetof(struct ftm_resp_session, bursts_left) == 0x18, "resp bursts_left");
_Static_assert(offsetof(struct ftm_resp_session, total_ftms) == 0x1c, "resp total_ftms");
_Static_assert(offsetof(struct ftm_resp_session, ftms_per_burst) == 0x20, "resp ftms_per_burst");
_Static_assert(offsetof(struct ftm_resp_session, burst_period) == 0x24, "resp burst_period");
_Static_assert(offsetof(struct ftm_resp_session, bursts_exp) == 0x26, "resp bursts_exp");
_Static_assert(offsetof(struct ftm_resp_session, burst_duration) == 0x28, "resp burst_duration");
_Static_assert(offsetof(struct ftm_resp_session, min_delta_ftm) == 0x2c, "resp min_delta_ftm");
_Static_assert(offsetof(struct ftm_resp_session, burst_slot) == 0x2d, "resp burst_slot");
_Static_assert(offsetof(struct ftm_resp_session, t1) == 0x30, "resp t1");
_Static_assert(offsetof(struct ftm_resp_session, t4) == 0x38, "resp t4");
_Static_assert(offsetof(struct ftm_resp_session, rssi) == 0x40, "resp rssi");
_Static_assert(offsetof(struct ftm_resp_session, dialog_token) == 0x41, "resp dialog_token");
_Static_assert(offsetof(struct ftm_resp_session, follow_up_token) == 0x42, "resp follow_up_token");
_Static_assert(offsetof(struct ftm_resp_session, asap) == 0x43, "resp asap");
_Static_assert(offsetof(struct ftm_resp_session, request_time) == 0x44, "resp request_time");
_Static_assert(offsetof(struct ftm_resp_session, initial_token) == 0x48, "resp initial_token");
_Static_assert(offsetof(struct ftm_resp_session, format_bw) == 0x49, "resp format_bw");
_Static_assert(offsetof(struct ftm_resp_session, msmt_timer) == 0x4c, "resp msmt_timer");
_Static_assert(offsetof(struct ftm_resp_session, session_timer) == 0x60, "resp session_timer");
_Static_assert(offsetof(struct ftm_resp_session, use_ht40) == 0x74, "resp use_ht40");
_Static_assert(offsetof(struct ftm_resp_session, phy_comp) == 0x78, "resp phy_comp");
_Static_assert(sizeof(struct ftm_resp_session) == 128, "ftm_create_responder_session() allocation");

_Static_assert(offsetof(struct ftm_resp_action_args, peer) == 0x4, "args peer");
_Static_assert(offsetof(struct ftm_resp_action_args, include_params) == 0xa, "args include_params");
_Static_assert(offsetof(struct ftm_resp_action_args, include_tsf_sync) == 0xb, "args include_tsf_sync");
_Static_assert(offsetof(struct ftm_resp_action_args, status) == 0xc, "args status");
_Static_assert(offsetof(struct ftm_resp_action_args, status_value) == 0xd, "args status_value");
_Static_assert(sizeof(struct ftm_resp_action_args) == 16, "action args size");

#endif
