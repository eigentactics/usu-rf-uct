/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * The Wi-Fi task request ("ioctl") that the public esp_wifi_* API in
 * ieee80211_api.o allocates, fills and hands to ieee80211_ioctl(), and the
 * command IDs and init-state values. The esp_err_t codes and public
 * wifi_* argument values the wrappers use live in wifi_defs.h.
 *
 * Request layout, from the retail ieee80211_ioctl.o consumers:
 *   - ieee80211_ioctl() rejects cmd > 116, rewrites flags (bit 0 when the
 *     caller is not the Wi-Fi task, bit 1 unless the request is an
 *     asynchronous IPC), and creates the wait semaphore at +16 when both
 *     bits are set;
 *   - ieee80211_ioctl_process() calls the handler at +4 with the request,
 *     stores the handler's return value at +12, then frees the request or
 *     gives the semaphore at +16;
 *   - the handlers read their inputs from +8, +12 and +20 (for example
 *     wifi_get_channel_process reads its two output pointers from +12 and
 *     +20). +12 is therefore an input that the result overwrites.
 * Every caller allocates the request with _wifi_zalloc(24) or
 * _wifi_malloc(24); ieee80211_ioctl or ieee80211_ioctl_process frees it.
 *
 * Many retail callers store a zero halfword at +8 and a zero byte at +10
 * even after _wifi_zalloc; their meaning is unknown, so they stay generic
 * (arg.u16 and arg.bytes[2]). For CMD_IPC, +8 is the IPC mode and the value
 * 2 makes ieee80211_ioctl post the request without waiting.
 */
#ifndef NET80211_IOCTL_H
#define NET80211_IOCTL_H

#include <stddef.h>
#include <stdint.h>

#include "wifi_defs.h"

/*
 * s_wifi_init_state (ieee80211_api.o). wifi_init_completed() and
 * ieee80211_ioctl() test for WIFI_INIT_STATE_INITED; esp_wifi_init_internal
 * and esp_wifi_deinit_internal log "init is in progress" for INITING and
 * "deinit is in progress" for DEINITING.
 */
enum wifi_init_state {
    WIFI_INIT_STATE_DEINITED = 1,
    WIFI_INIT_STATE_INITING = 2,
    WIFI_INIT_STATE_INITED = 3,
    WIFI_INIT_STATE_DEINITING = 4,
};

/*
 * Request command IDs. Each name comes from the handler its retail caller
 * installs at +4 (in parentheses). ieee80211_ioctl() also admits
 * WIFI_IOCTL_DEINIT and WIFI_IOCTL_INIT before init completes, admits
 * WIFI_IOCTL_STOP and WIFI_IOCTL_SET_RXCB while a stop is in progress, and
 * ieee80211_ioctl_process() skips the PM wake hooks for 52..54 and 57..81 on
 * a non-root mesh node. IDs without a known caller are left out.
 */
enum wifi_ioctl_cmd {
    WIFI_IOCTL_DEINIT = 0,                  /* wifi_deinit_process */
    WIFI_IOCTL_START = 1,                   /* wifi_start_process */
    WIFI_IOCTL_STOP = 2,                    /* wifi_stop_process */
    WIFI_IOCTL_CONNECT = 3,                 /* wifi_connect_process */
    WIFI_IOCTL_DISCONNECT = 4,              /* wifi_disconnect_process */
    WIFI_IOCTL_SCAN_START = 5,              /* wifi_scan_start_process */
    WIFI_IOCTL_SCAN_STOP = 6,               /* wifi_scan_stop_process */
    WIFI_IOCTL_GET_AP_LIST = 7,             /* wifi_get_ap_list_process */
    WIFI_IOCTL_GET_AP_INFO = 8,             /* wifi_get_ap_info_process */
    WIFI_IOCTL_GET_STA_LIST = 9,            /* wifi_get_sta_list_process */
    WIFI_IOCTL_SET_MODE = 10,               /* wifi_set_mode_process */
    WIFI_IOCTL_SET_CONFIG = 11,             /* wifi_set_config_process */
    WIFI_IOCTL_SET_PROTOCOL = 12,           /* wifi_set_protocol_process */
    WIFI_IOCTL_GET_PROTOCOL = 13,           /* wifi_get_protocol_process */
    WIFI_IOCTL_SET_BW = 14,                 /* wifi_set_bw_process */
    WIFI_IOCTL_GET_BW = 15,                 /* wifi_get_bw_process */
    WIFI_IOCTL_SET_CHANNEL = 16,            /* wifi_set_channel_process */
    WIFI_IOCTL_SET_HOME_CHANNEL = 17,       /* wifi_set_home_channel_process */
    WIFI_IOCTL_GET_CHANNEL = 18,            /* wifi_get_channel_process */
    WIFI_IOCTL_SET_PS = 19,                 /* wifi_set_ps_process */
    WIFI_IOCTL_SET_COUNTRY = 20,            /* wifi_set_country */
    WIFI_IOCTL_GET_COUNTRY = 21,            /* wifi_get_country */
    WIFI_IOCTL_SET_MAC = 22,                /* wifi_set_mac_process */
    WIFI_IOCTL_SET_PROMIS = 23,             /* wifi_set_promis_process */
    WIFI_IOCTL_SET_PROMIS_CTRL_FILTER = 24, /* wifi_set_promis_ctrl_filter_process */
    WIFI_IOCTL_RESTART = 25,                /* wifi_restart_process */
    WIFI_IOCTL_SET_RXCB = 26,               /* wifi_set_rxcb_process */
    WIFI_IOCTL_SET_AUTO_CONNECT = 27,       /* wifi_set_auto_connect_process */
    WIFI_IOCTL_RESTORE = 28,                /* wifi_restore_process */
    WIFI_IOCTL_SET_VND_IE = 29,             /* wifi_set_vnd_ie_process */
    WIFI_IOCTL_SET_VND_IE_CB = 30,          /* wifi_set_vnd_ie_cb_process */
    WIFI_IOCTL_SET_PROMIS_FILTER = 31,      /* wifi_set_promis_filter_process */
    WIFI_IOCTL_SET_MAX_TPW = 32,            /* wifi_set_max_tpw */
    WIFI_IOCTL_SET_EVENT_MASK = 33,         /* wifi_set_event_mask */
    WIFI_IOCTL_SET_CSI = 34,                /* wifi_set_csi */
    WIFI_IOCTL_SET_CSI_CONFIG = 35,         /* wifi_csi_set_config */
    WIFI_IOCTL_SET_FIX_RATE = 36,           /* wifi_set_fix_rate_process */
    WIFI_IOCTL_DEAUTH_STA = 37,             /* wifi_deauth_sta_process */
    WIFI_IOCTL_INIT = 38,                   /* wifi_init_process */
    WIFI_IOCTL_WPA2_ENT_ENABLE = 41,        /* wifi_wpa2_ent_enable_process */
    WIFI_IOCTL_WPA2_ENT_DISABLE = 42,       /* wifi_wpa2_ent_disable_process */
    WIFI_IOCTL_SET_LOG_MOD = 43,            /* wifi_set_log_mod_process */
    WIFI_IOCTL_SET_WPS_TYPE = 44,           /* wifi_set_wps_type_process */
    WIFI_IOCTL_SET_WPS_STATUS = 45,         /* wifi_set_wps_status_process */
    WIFI_IOCTL_SET_APPIE = 46,              /* wifi_set_appie_process */
    WIFI_IOCTL_SET_WPS_CB = 47,             /* wifi_set_wps_cb_process */
    WIFI_IOCTL_INTERNAL_IOCTL = 48,         /* wifi_internal_ioctl_process */
    WIFI_IOCTL_IPC = 49,                    /* wifi_ipc_process */
    WIFI_IOCTL_GET_TSF_TIME = 50,           /* wifi_get_tsf_time_process */
    WIFI_IOCTL_FTM_START_INITIATOR = 51,    /* wifi_ftm_start_initiator_process */
    WIFI_IOCTL_MESH_IE_SET = 53,            /* wifi_mesh_ie_set_progress */
    WIFI_IOCTL_MESH_IE_GET = 54,            /* wifi_mesh_ie_get_progress */
    WIFI_IOCTL_MESH_IE_INIT = 55,           /* wifi_mesh_ie_init_progress */
    WIFI_IOCTL_MESH_IE_DEINIT = 56,         /* wifi_mesh_ie_deinit_progress */
    WIFI_IOCTL_MESH_IE_CRYPTO_FUNCS_SET = 57, /* wifi_mesh_ie_crypto_funcs_set_progress */
    WIFI_IOCTL_MESH_IE_CRYPTO_KEY_SET = 58, /* wifi_mesh_ie_crypto_key_set_progress */
    WIFI_IOCTL_MESH_STA_DISASSOC = 59,      /* wifi_mesh_sta_disassoc_progress */
    WIFI_IOCTL_MESH_SET_BEACON_INTERVAL = 60, /* wifi_mesh_set_beacon_interval_progress */
    WIFI_IOCTL_MESH_ASSOC_EXPIRE_SET = 61,  /* wifi_mesh_assoc_expire_set_progress */
    WIFI_IOCTL_MESH_ROUTER_BSSID_SET = 62,  /* wifi_mesh_router_bssid_set_progress */
    WIFI_IOCTL_MESH_ROUTER_BSSID_GET = 63,  /* wifi_mesh_router_bssid_get_progress */
    WIFI_IOCTL_MESH_ROOTS_IE_SET = 64,      /* wifi_mesh_roots_ie_set_progress */
    WIFI_IOCTL_MESH_ROOTS_IE_GET = 65,      /* wifi_mesh_roots_ie_get_progress */
    WIFI_IOCTL_MESH_ROOT_CONFLICTS_SET = 66, /* wifi_mesh_root_conflicts_set_progress */
    WIFI_IOCTL_MESH_PARENT_MONITOR_SET = 67, /* wifi_mesh_parent_monitor_set_progress */
    WIFI_IOCTL_MESH_PARENT_MONITOR_GET = 68, /* wifi_mesh_parent_monitor_get_progress */
    WIFI_IOCTL_MESH_PARENT_CANDIDATE_SET = 69, /* wifi_mesh_parent_candidate_set_progress */
    WIFI_IOCTL_MESH_PARENT_CANDIDATE_GET = 70, /* wifi_mesh_parent_candidate_get_progress */
    WIFI_IOCTL_MESH_PARENT_CANDIDATE_CLEAR = 71, /* wifi_mesh_parent_candidate_clear_progress */
    WIFI_IOCTL_MESH_RSSI_THRESHOLD_SET = 72, /* wifi_mesh_rssi_threshold_set_progress */
    WIFI_IOCTL_MESH_RSSI_THRESHOLD_GET = 73, /* wifi_mesh_rssi_threshold_get_progress */
    WIFI_IOCTL_MESH_IS_ROOTS_FOUND = 74,    /* wifi_mesh_is_roots_found_progress */
    WIFI_IOCTL_MESH_SWITCH_CHANNEL = 75,    /* wifi_mesh_switch_channel_progress */
    WIFI_IOCTL_MESH_PS_DUTY_CYCLE_SET = 76, /* wifi_mesh_ps_duty_cycle_set_process */
    WIFI_IOCTL_MESH_PS_DUTY_CYCLE_GET = 77, /* wifi_mesh_ps_duty_cycle_get_process */
    WIFI_IOCTL_MESH_PS_DUTY_EXT_GET = 79,   /* wifi_mesh_ps_duty_ext_get_process */
    WIFI_IOCTL_SEND_MGMT_FRAME = 82,        /* wifi_send_mgmt_frame */
    WIFI_IOCTL_SET_RSSI_THRESHOLD = 83,     /* wifi_set_rssi_threshold */
    WIFI_IOCTL_REGISTER_MGMT_FRAME = 84,    /* wifi_register_mgmt_frame */
    WIFI_IOCTL_ACTION_TX = 85,              /* wifi_action_tx_process */
    WIFI_IOCTL_ROC = 86,                    /* wifi_roc_process */
    WIFI_IOCTL_CONFIGURE_WAKE_WINDOW = 87,  /* wifi_configure_wake_window_process */
    WIFI_IOCTL_DISABLE_PMF_CONFIG = 89,     /* wifi_disable_pmf_config_process */
    WIFI_IOCTL_CLEAR_AP_LIST = 90,          /* wifi_clear_ap_list_process */
    WIFI_IOCTL_MESH_ACT_DUTY_SIGNALING = 91, /* wifi_mesh_act_duty_signaling_process */
    WIFI_IOCTL_UPDATE_TSF_TICK_INTERVAL = 92, /* wifi_update_tsf_tick_interval_process */
    WIFI_IOCTL_AP_REMOVE_STA_NODE = 94,     /* wifi_ap_remove_sta_node_process */
    WIFI_IOCTL_SET_DYNAMIC_CS = 95,         /* wifi_set_dynamic_cs_process */
    WIFI_IOCTL_AP_STA_SAE_AUTH_DONE = 96,   /* wifi_ap_sta_sae_auth_done_process */
    WIFI_IOCTL_FORCE_WAKEUP = 97,           /* wifi_force_wakeup_process */
    WIFI_IOCTL_UPDATE_LISTEN_INTERVAL = 98, /* wifi_update_listen_interval_process */
    WIFI_IOCTL_GET_AP_RECORD = 99,          /* wifi_get_ap_record_process */
    WIFI_IOCTL_SET_BAND = 101,              /* wifi_set_band_process */
    WIFI_IOCTL_SET_SCAN_PARAMS = 102,       /* wifi_set_scan_params_process */
    WIFI_IOCTL_GET_SCAN_PARAMS = 103,       /* wifi_get_scan_params_process */
    WIFI_IOCTL_COEX_PWR = 104,              /* wifi_coex_pwr_process */
    WIFI_IOCTL_SET_BAND_MODE = 105,         /* wifi_set_band_mode_process */
    WIFI_IOCTL_SAMPLE_BEACON = 106,         /* wifi_sample_beacon_process */
    WIFI_IOCTL_TBTT_QUICK_WAKE_CONFIGURE = 107, /* wifi_tbtt_quick_wake_configure_process */
    WIFI_IOCTL_SOFTAP_SET_OBSS_OVERLAP = 108, /* wifi_softap_set_obss_overlap_process */
    WIFI_IOCTL_CONFIGURE_WAKE_INTERVAL = 109, /* wifi_configure_wake_interval_process */
    WIFI_IOCTL_GET_PROTOCOLS = 110,         /* wifi_get_protocols_process */
    WIFI_IOCTL_SET_VND_IE_CB_WITH_RET = 111, /* wifi_set_vnd_ie_cb_with_ret_process */
    WIFI_IOCTL_GET_HOME_CHANNEL = 112,      /* wifi_get_home_channel_process */
    WIFI_IOCTL_OFFCHAN_CANCEL = 115,        /* wifi_offchan_cancel_process */
    WIFI_IOCTL_STA_GET_BSS_CHANNEL = 116,   /* wifi_sta_get_bss_channel_process */
    WIFI_IOCTL_CMD_MAX = 116,               /* ieee80211_ioctl rejects larger IDs */
};

/* ieee80211_ioctl() writes these to flags; callers leave them zero. */
#define WIFI_IOCTL_F_POSTED 0x01u /* caller is not the Wi-Fi task: post it */
#define WIFI_IOCTL_F_WAIT   0x02u /* caller waits for the result */

/* ieee80211_ioctl() posts CMD_IPC without waiting when arg.u8 is this. */
#define WIFI_IOCTL_IPC_ASYNC 2u

/* One 32-bit request slot. The handler decides which view it reads. */
union wifi_ioctl_arg {
    uint8_t u8;
    uint16_t u16;
    uint32_t u32;
    int32_t i32;
    void *ptr;
    const void *cptr;
    uint8_t bytes[4];
};

_Static_assert(sizeof(union wifi_ioctl_arg) == 4, "wifi_ioctl_arg size");

typedef int (*wifi_ioctl_handler_t)(void *request);

struct wifi_ioctl_req {
    uint8_t cmd;                    /* +0:  enum wifi_ioctl_cmd */
    uint8_t flags;                  /* +1:  WIFI_IOCTL_F_*, set by ieee80211_ioctl */
    uint8_t reserved_2[2];
    wifi_ioctl_handler_t handler;   /* +4:  run on the Wi-Fi task */
    union wifi_ioctl_arg arg;       /* +8:  first input */
    union {
        union wifi_ioctl_arg arg2;  /* +12: second input ... */
        int result;                 /*      ... replaced by the handler result */
    };
    void *sem;                      /* +16: wait semaphore, set by ieee80211_ioctl */
    union wifi_ioctl_arg arg3;      /* +20: third input */
};

_Static_assert(offsetof(struct wifi_ioctl_req, cmd) == 0, "cmd");
_Static_assert(offsetof(struct wifi_ioctl_req, flags) == 1, "flags");
_Static_assert(offsetof(struct wifi_ioctl_req, handler) == 4, "handler");
_Static_assert(offsetof(struct wifi_ioctl_req, arg) == 8, "arg");
_Static_assert(offsetof(struct wifi_ioctl_req, arg2) == 12, "arg2");
_Static_assert(offsetof(struct wifi_ioctl_req, result) == 12, "result");
_Static_assert(offsetof(struct wifi_ioctl_req, sem) == 16, "sem");
_Static_assert(offsetof(struct wifi_ioctl_req, arg3) == 20, "arg3");
_Static_assert(sizeof(struct wifi_ioctl_req) == 24, "wifi_ioctl_req size");

/*
 * net80211_funcs slots the SoftAP configuration handlers call, as
 * net80211_softap_funcs_init() fills them (table + 200 .. + 212).
 */
#define NET80211_FUNCS_SOFTAP_START      50 /* wifi_softap_start */
#define NET80211_FUNCS_SOFTAP_STOP       51 /* wifi_softap_stop */
#define NET80211_FUNCS_SOFTAP_SET_CONFIG 52 /* wifi_softap_set_config */
#define NET80211_FUNCS_SOFTAP_GET_CONFIG 53 /* wifi_softap_get_config */

/*
 * wifi_mgmt_frm_req_t (ESP-IDF v6.1.1 wpa_supplicant esp_wifi_driver.h),
 * the argument of esp_wifi_send_mgmt_frm_internal(). The data_len payload
 * bytes follow da.
 */
struct wifi_mgmt_frm_req {
    uint32_t ifx;                   /* +0:  wifi_interface_t */
    uint8_t subtype;                /* +4:  management subtype byte, e.g. 0xb0 auth */
    uint8_t reserved_5[3];
    uint32_t data_len;              /* +8 */
    uint8_t da[6];                  /* +12 */
    uint8_t data[];                 /* +18 */
};

_Static_assert(offsetof(struct wifi_mgmt_frm_req, subtype) == 4, "subtype");
_Static_assert(offsetof(struct wifi_mgmt_frm_req, data_len) == 8, "data_len");
_Static_assert(offsetof(struct wifi_mgmt_frm_req, da) == 12, "da");
_Static_assert(offsetof(struct wifi_mgmt_frm_req, data) == 18, "data");

/*
 * WIFI_IOCTL_SEND_MGMT_FRAME: wifi_send_mgmt_frame() reads the
 * wifi_mgmt_frm_req from +20 (arg3) on.
 */
#define WIFI_IOCTL_MGMT_FRM_REQ_OFFSET offsetof(struct wifi_ioctl_req, arg3)

/*
 * Validates, posts or runs the request and returns the handler result;
 * always consumes the request.
 */
int ieee80211_ioctl(struct wifi_ioctl_req *req);

/* Nonzero once esp_wifi_init has completed (wifi_init_completed.c). */
int wifi_init_completed(void);

#endif /* NET80211_IOCTL_H */
