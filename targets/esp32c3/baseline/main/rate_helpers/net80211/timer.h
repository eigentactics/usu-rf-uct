/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * net80211 timer dispatch (ieee80211_timer.o).
 *
 * ieee80211_timer_process() wraps an expired timer in an 8-byte message
 * {type, arg} and posts it to the PP task. ieee80211_timer_do_process()
 * later looks the type up in g_timer_info (28 entries of {id, handler})
 * and calls the handler with the message. Most handlers are static
 * initialisers in the retail .data; ieee80211_register_hostap_timer() and
 * ieee80211_register_ftm_timer() fill the remaining slots at run time.
 *
 * Timer IDs are named after the handler the retail table (or the
 * registration function) binds to them.
 */
#ifndef NET80211_TIMER_H
#define NET80211_TIMER_H

#include <stddef.h>
#include <stdint.h>

enum net80211_timer_id {
    NET80211_TIMER_CONNECT = 0x00,              /* ieee80211_timer_connect */
    NET80211_TIMER_SCAN_INTER_CHAN = 0x01,      /* ieee80211_scan_inter_chan */
    NET80211_TIMER_SCAN_ENTER_OP_CHAN = 0x02,   /* ieee80211_scan_enter_op_chan */
    NET80211_TIMER_CSA = 0x03,                  /* ieee80211_csa */
    NET80211_TIMER_PROBE_SEND = 0x04,           /* ieee80211_probe_send */
    NET80211_TIMER_BEACON = 0x05,               /* ieee80211_beacon */
    NET80211_TIMER_HANDSHAKE = 0x06,            /* ieee80211_handshake */
    NET80211_TIMER_CHM_DWELL = 0x08,            /* ieee80211_chm_dwell */
    NET80211_TIMER_SEND_BEACON = 0x09,          /* ieee80211_send_beacon (hostap registration) */
    NET80211_TIMER_ADDBA = 0x0a,                /* ieee80211_addba */
    NET80211_TIMER_AUTH = 0x0b,                 /* ieee80211_auth */
    NET80211_TIMER_HOSTAP_HANDLE = 0x0c,        /* ieee80211_hostap_handle (hostap registration) */
    NET80211_TIMER_ASSOC = 0x0d,                /* ieee80211_assoc */
    NET80211_TIMER_STA_TRY_SA_QUERY = 0x0e,     /* ieee80211_sta_try_sa_query */
    NET80211_TIMER_STA_SA_QUERY_TIMEOUT = 0x0f, /* ieee80211_sta_sa_query_timeout */
    NET80211_TIMER_STA_RETRY_ASSOC = 0x10,      /* ieee80211_sta_retry_assoc */
    NET80211_TIMER_AMPDU_AGE = 0x12,            /* ieee80211_ampdu_age_handle */
    NET80211_TIMER_SEND_FTMR = 0x13,            /* ieee80211_send_ftmr (FTM registration) */
    NET80211_TIMER_TX_FTM_MSMT = 0x14,          /* ieee80211_tx_ftm_msmt (FTM registration) */
    NET80211_TIMER_FTM_REQ_TIMEOUT = 0x15,      /* ieee80211_ftm_req_timeout (FTM registration) */
    NET80211_TIMER_FTM_SESS_TIMEOUT = 0x16,     /* ieee80211_ftm_sess_timeout (FTM registration) */
    NET80211_TIMER_AP_TRY_SA_QUERY = 0x17,      /* ieee80211_ap_try_sa_query */
    NET80211_TIMER_AP_SA_QUERY_TIMEOUT = 0x18,  /* ieee80211_ap_sa_query_timeout */
    NET80211_TIMER_CNX_CONNECT_NEXT_AP = 0x19,  /* ieee80211_cnx_connect_next_ap */
    NET80211_TIMER_SEND_WAKE_NULL = 0x1a,       /* ieee80211_send_wake_null */
    NET80211_TIMER_STA_RESET_RMAC = 0x1b,       /* ieee80211_sta_reset_rmac */
};

/* Message built by ieee80211_timer_process() (_wifi_malloc(8)). */
struct net80211_timer_msg {
    uint8_t type;                    /* +0x0: enum net80211_timer_id */
    uint8_t reserved_1[3];
    void *arg;                       /* +0x4: timer argument */
};

typedef int (*net80211_timer_handler_t)(struct net80211_timer_msg *msg);

/* One g_timer_info entry; the retail table is 28 entries (224 bytes). */
struct net80211_timer_info {
    uint8_t id;                      /* +0x0: enum net80211_timer_id, read as a byte */
    uint8_t reserved_1[3];
    net80211_timer_handler_t handler; /* +0x4: NULL when unregistered */
};

#define NET80211_TIMER_INFO_COUNT 28

_Static_assert(offsetof(struct net80211_timer_msg, arg) == 4, "arg");
_Static_assert(sizeof(struct net80211_timer_msg) == 8, "timer message is 8 bytes");
_Static_assert(offsetof(struct net80211_timer_info, handler) == 4, "handler");
_Static_assert(sizeof(struct net80211_timer_info) == 8, "g_timer_info entry");

extern struct net80211_timer_info g_timer_info[NET80211_TIMER_INFO_COUNT];

#endif
