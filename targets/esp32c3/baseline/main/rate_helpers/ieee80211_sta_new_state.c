/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"

extern uint8_t *g_misc_nvs;
extern uint8_t g_mesh_is_root;
extern uint8_t send_deauth;
extern uint8_t s_disconnect_evt_pending;
extern uint8_t s_pending_disconnect_evt[sizeof(struct wifi_event_sta_disconnected)];
extern uint8_t send_wake_null_timer[20];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern struct wifi_nvs *wifi_nvs_get(void);
extern void wifi_nvs_reset_current_ap_info(void);
extern int sta_update_power_off_reset_flag(uint32_t);
extern void pm_send_probe_stop(void);
extern void pm_on_coex_schm_status_config(uint32_t);
extern void pm_on_coex_schm_process_restart(void);
extern void pm_wake_done(void);
extern void pm_coex_set_reconnect_policy(void);
extern void pm_wake_up(void);
extern void cnx_add_to_blacklist(void *);
extern void cnx_sta_leave(struct net80211_vap *, struct net80211_node *);
extern void cnx_remove_all_rc(void);
extern void cnx_connect_next_ap(void);
extern void cnx_sta_associated(struct net80211_vap *, struct net80211_node *, uint32_t);
extern void cnx_auth_done(void);
extern void cnx_auth_timeout(void);
extern void cnx_assoc_timeout(void);
extern void send_wake_null_timeout(void);
extern uint32_t mesh_sta_auth_expire_time(void);
extern uint32_t ic_get_ptk_alg(uint32_t);
extern void hal_crypto_enable(uint32_t, uint32_t, uint32_t, uint32_t);
extern void ic_del_ptk_and_gtk_alg(uint32_t);
extern void wl_clear_ap_no_lr(void);
extern void wifi_event_post(uint32_t, void *, uint32_t);
extern void *wifi_sta_get_prof_password(void);

/* The retail caller consumes a0 on some paths despite the void declaration. */
extern void ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern int send_mgmt_result(void *, uint32_t, uint32_t)
    __asm__("ieee80211_send_mgmt");

typedef void (*word_callback_t)(uint32_t);
typedef void (*security_begin_t)(void);
typedef void (*security_password_t)(void *, uint32_t);

typedef struct __attribute__((packed, may_alias)) {
    uint32_t value;
} word_field_t;

typedef struct __attribute__((packed, may_alias)) {
    uint16_t value;
} half_field_t;

#define WORD(base, offset) \
    (((word_field_t *)((uint8_t *)(base) + (offset)))->value)
#define HALF(base, offset) \
    (((half_field_t *)((uint8_t *)(base) + (offset)))->value)
#define PTR(base, offset) ((uint8_t *)(uintptr_t)WORD(base, offset))
/* Lvalue forms: the retail code reads these fields unaligned. */
#define LWORD(lvalue) WORD(&(lvalue), 0)
#define LHALF(lvalue) HALF(&(lvalue), 0)
#define SLOT(field) (g_osi_funcs_p->field)
#define LOG(...) wifi_log(1, 4, 4, __VA_ARGS__)

static const char *state_label(uint32_t state)
{
    static const char *const labels[8] = {
        "init", "scan", "auth", "assoc", "cac", "run", "csa", "sleep"
    };

    return state < 8 ? labels[state] : "unknown";
}

static void finish_timer(void *timer)
{
    SLOT(_timer_disarm)(timer);
    SLOT(_timer_done)(timer);
}

static void replace_timer_callback(void *timer, void (*callback)(void))
{
    finish_timer(timer);
    SLOT(_timer_setfn)(timer, (void *)callback, 0);
}

static void coex_restart_if_enabled(void)
{
    if (SLOT(_coex_status_get)())
        pm_on_coex_schm_process_restart();
}

static void stop_probe(struct net80211_vap *sta)
{
    if (sta->probe_recovery) {
        sta->probe_recovery = 0;
        pm_send_probe_stop();
    }
}

static int mesh_nonroot(void)
{
    return LWORD(g_ic.mesh_enabled) != 0 && !g_mesh_is_root;
}

/* g_ic.sta_vif->connect_status */
static uint8_t connection_mode(void)
{
    return ((struct net80211_vap *)PTR(&g_ic.sta_vif, 0))->connect_status;
}

static void change_mode(unsigned previous, unsigned next)
{
    LOG("connect status %d -> %d", previous, next);
    ((struct net80211_vap *)PTR(&g_ic.sta_vif, 0))->connect_status = (uint8_t)next;
}

static void report_reason(uint8_t reason)
{
    struct wpa_funcs *callbacks = (struct wpa_funcs *)PTR(&g_ic.wpa_cb, 0);
    word_callback_t callback =
        (word_callback_t)(uintptr_t)LWORD(callbacks->wpa_sta_disconnected_cb);
    callback(reason);
}

/* sta.ssid in NVS: 32-bit length, then the 32 SSID bytes. */
static void fill_disconnect_event(struct wifi_event_sta_disconnected *event,
                                  struct net80211_vap *sta, struct wifi_nvs *nvs)
{
    memcpy(event->bssid, sta->bssid, sizeof event->bssid);
    memcpy(event->ssid, nvs->sta_ssid + sizeof(uint32_t),
           sizeof event->ssid);
    event->ssid_len = (uint8_t)WORD(nvs->sta_ssid, 0);
    wl_clear_ap_no_lr();
}

static int mesh_reason(uint8_t reason)
{
    return (uint8_t)(reason - 100) <= 11;
}

static void init_from_running(struct net80211_vap *sta, struct net80211_node *peer, uint8_t tag,
                              int32_t arg, uint8_t code, struct wifi_event_sta_disconnected *event,
                              int *post_now)
{
    unsigned mode, subtype, tx_reason;

    if (connection_mode() == 1) {
        pm_wake_done();
        pm_coex_set_reconnect_policy();
        if ((uint8_t)(g_ic.sta_security.dot11_authmode - 1) > 1)
            finish_timer(send_wake_null_timer);
    }

    if (tag == 160 || tag == 192) {
        LOG("recv deauth/disassoc");
        if (LHALF(g_ic.sta_security.pmf_config))
            LHALF(g_ic.sta_security.pmf_config) = 0;
        event->reason = code;
        *post_now = 1;
        if (!WORD(g_misc_nvs, 8)) {
            mode = connection_mode();
            if (mode == 5) {
                change_mode(mode, 4);
            } else {
                change_mode(mode, 2);
                cnx_add_to_blacklist(peer->macaddr);
            }
        }
    } else {
        subtype = 192;
        tx_reason = code;
        if (tag != 0) {
            event->reason = 8;
            change_mode(connection_mode(), 6);
            LOG("send diassoc(%d)", 8u);
            subtype = 160;
            tx_reason = 8;
        } else {
            mode = connection_mode();
            switch (code) {
            case 204:
            case 15:
                event->reason = code;
                change_mode(mode, 2);
                /* retail logs the same message for both 204 and 15 */
                LOG("send deauth for 4 way handshake timeout(%d)", (unsigned)code);
                cnx_add_to_blacklist(peer->macaddr);
                tx_reason = 15;
                break;
            case 200:
                event->reason = code;
                change_mode(mode, 3);
                LOG("send diassoc for beacon timeout(%d)", 200u);
                subtype = 160;
                tx_reason = 4;
                break;
            case 2:
                event->reason = code;
                change_mode(mode, 6);
                tx_reason = 3;
                break;
            case 4:
                event->reason = code;
                change_mode(mode, 6);
                subtype = 160;
                break;
            case 209:
                event->reason = code;
                change_mode(mode, 6);
                subtype = 160;
                tx_reason = 4;
                break;
            case 0:
                event->reason = 8;
                change_mode(mode, 6);
                LOG("stop beacon/connect timer, send disassoc(%d)", 8u);
                subtype = 160;
                tx_reason = 8;
                break;
            default:
                change_mode(mode, 6);
                if (code == 12) {
                    event->reason = 207;
                    g_ic.reserved_278[0x278 - 0x278] = 1;    /* g_ic +0x278: meaning not recovered */
                } else {
                    event->reason = code;
                }
                break;
            }
        }
        *post_now = send_mgmt_result(peer, subtype, tx_reason);
    }

    LOG("sta leave");
    cnx_sta_leave(sta, peer);
    hal_crypto_enable(0, ic_get_ptk_alg(0), 1, 0);
    ic_del_ptk_and_gtk_alg(0);
}

static void init_from_assoc(struct net80211_vap *sta, struct net80211_node *peer, uint8_t tag,
                            uint8_t code, struct wifi_event_sta_disconnected *event, int *post_now)
{
    unsigned mode = connection_mode();
    unsigned logged_reason;

    if (code == 0 || code == 208)
        change_mode(mode, 6);
    else if (mode != 2)
        change_mode(mode, 4);

    if (LWORD(sta->bss)) {
        if (!mesh_nonroot())
            cnx_add_to_blacklist(peer->macaddr);
        if (code == 39) {
            *post_now = send_mgmt_result(peer, 192, 39);
        } else if (code == 0) {
            LHALF(g_ic.sta_security.pmf_config) = 0;
            peer->pmf_enabled = 0;
            *post_now = send_mgmt_result(peer, 192, 3);
        }
        pm_wake_done();
        pm_coex_set_reconnect_policy();
        cnx_sta_leave(sta, (struct net80211_node *)PTR(&sta->bss, 0));
    }

    /* Retail names the reason in the log; the event code can differ from it. */
    const char *reason_fmt;
    if ((tag & 223u) == 16) {
        switch (code) {
        case 17:
            event->reason = 5;   logged_reason = 5;   reason_fmt = "reason: assoc too many(%d)"; break;
        case 53:
            event->reason = 49;  logged_reason = 49;  reason_fmt = "reason: Invalid PMKID(%d)"; break;
        case 208:
            event->reason = 208; logged_reason = 208; reason_fmt = "reason: assoc comeback time too long(%d)"; break;
        default:
            event->reason = 203; logged_reason = code; reason_fmt = "reason: assoc fail(status - %d)"; break;
        }
    } else if (code == 4 || code == 5 || code == 39) {
        event->reason = code;
        logged_reason = code;
        reason_fmt = code == 4 ? "reason: disassoc due to inactivity(%d)" :
                     code == 5 ? "reason: assoc too many(%d)" : "reason: Timeout(%d)";
    } else if (code == 0) {
        event->reason = 3;
        logged_reason = 3;
        reason_fmt = "reason: sta leave(%d)";
    } else {
        event->reason = LWORD(g_ic.mesh_enabled) ? (mesh_reason(code) ? code : 202) : 203;
        logged_reason = code;
        reason_fmt = "reason: assoc fail(rc - %d)";
    }
    LOG(reason_fmt, (int)logged_reason);
}

static void init_from_auth(struct net80211_vap *sta, struct net80211_node *peer, uint8_t code,
                           struct wifi_event_sta_disconnected *event)
{
    unsigned mode = connection_mode();

    if (!code) {
        change_mode(mode, 6);
    } else {
        if (mode != 2)
            change_mode(mode, 4);
        if (code == 202 || code == 6) {
            unsigned security = g_ic.sta_security.authmode;
            if (security == NET80211_AUTH_WPA3_PSK || security == NET80211_AUTH_WPA3_PSK_EXT_KEY)
                wifi_nvs_reset_current_ap_info();
        }
    }

    if (code == 2) {
        event->reason = 2;
        LOG("reason: auth expire(%d)", 2);
    } else if (LWORD(g_ic.mesh_enabled)) {
        if (code == 5 || code == 17)
            event->reason = 5;
        else if (mesh_reason(code))
            event->reason = code;
        else
            event->reason = code == 0 ? 3 : 202;
    } else {
        event->reason = code == 5 ? 5 : (code == 0 ? 3 : 202);
        LOG(code == 5 ? "reason: assoc too many(%d)" :
            code == 0 ? "reason: sta leave(%d)" : "reason: auth fail(%d)", (int)event->reason);
    }

    if (LWORD(sta->bss)) {
        if (!mesh_nonroot())
            cnx_add_to_blacklist(peer->macaddr);
        pm_wake_done();
        pm_coex_set_reconnect_policy();
        cnx_sta_leave(sta, (struct net80211_node *)PTR(&sta->bss, 0));
    }
}

int ieee80211_sta_new_state(struct ieee80211com *ic, uint32_t next, int32_t arg)
{
    struct net80211_vap *sta = (struct net80211_vap *)PTR(&ic->sta_vif, 0);
    struct wifi_nvs *nvs = g_wifi_nvs;
    struct wifi_nvs *current_nvs = wifi_nvs_get();
    uint32_t old = LWORD(sta->state);
    uint8_t tag = (uint8_t)arg;
    uint8_t code = (uint8_t)((uint32_t)arg >> 8);
    struct net80211_node *peer;
    _Alignas(4) struct wifi_event_sta_disconnected event_buf;
    struct wifi_event_sta_disconnected *const event = &event_buf;

    wifi_log(1, 4, 3, "state: %s -> %s (0x%x)",
             state_label(old), state_label(next), (long)arg);
    LWORD(sta->state) = next;
    sta_update_power_off_reset_flag(next);

    peer = (struct net80211_node *)PTR(&sta->bss, 0);
    if (peer) {
        *(uint8_t *)&event->rssi = *(const uint8_t *)&peer->rssi;   /* raw byte copy */
    } else {
        event->rssi = -128;           /* no RSSI without a BSS node */
        peer = (struct net80211_node *)PTR(&sta->bcast_node, 0);
    }

    switch (next) {
    case NET80211_S_INIT: {
        int post_now = 1;
        unsigned count, i;

        if (s_disconnect_evt_pending) {
            wifi_event_post(NET80211_WIFI_EVENT_STA_DISCONNECTED,
                            s_pending_disconnect_evt,
                            sizeof s_pending_disconnect_evt);
            s_disconnect_evt_pending = 0;
        }
        SLOT(_coex_wifi_release)(1);
        LOG("stop beacon and connect timers");
        stop_probe(sta);
        finish_timer(sta->beacon_timer);
        finish_timer(sta->mlme_timer);
        pm_on_coex_schm_status_config(0);
        coex_restart_if_enabled();

        switch (old) {
        case NET80211_S_RUN:
        case NET80211_S_SLEEP:
            init_from_running(sta, peer, tag, arg, code, event, &post_now);
            break;
        case NET80211_S_ASSOC:
            init_from_assoc(sta, peer, tag, code, event, &post_now);
            break;
        case NET80211_S_AUTH:
            init_from_auth(sta, peer, code, event);
            break;
        default:
            if (!LWORD(g_ic.mesh_enabled))
                return 0;
            wifi_log(1, 4, 3, "unexpected state: %s -> %s (%x)",
                     state_label(old), "init", (long)arg);
            /* Retail does not initialize the reason byte on this path. */
            event->reason = code;
            break;
        }

        report_reason(event->reason);
        if (arg == 0 && (event->reason == 8 || event->reason == 3))
            cnx_remove_all_rc();

        count = NET80211_CNX_BYTES[NET80211_CNX_OFFSET(rc_count)];
        for (i = 0; i < count; ++i) {
            if (!PTR(NET80211_CNX_BYTES,
                     NET80211_CNX_OFFSET(rc) + 4 * i)
                     [offsetof(struct net80211_node, rc_skip)])
                break;
        }
        if (count && i == count)
            cnx_remove_all_rc();

        if (!mesh_nonroot() &&
            NET80211_CNX_BYTES[NET80211_CNX_OFFSET(rc_count)]) {
            pm_wake_up();
            cnx_connect_next_ap();
            return 0;
        }

        fill_disconnect_event(event, sta, nvs);
        wifi_log(1, 36, 4, "Send disconnect event, reason=%d, AP number=%d",
                 (unsigned)event->reason,
                 (unsigned)NET80211_CNX_BYTES[NET80211_CNX_OFFSET(rc_count)]);
        if (post_now) {
            wifi_event_post(NET80211_WIFI_EVENT_STA_DISCONNECTED, event, sizeof *event);
        } else {
            memcpy(s_pending_disconnect_evt, event, sizeof *event);
            s_disconnect_evt_pending = 1;
        }
        return 0;
    }

    case NET80211_S_AUTH:
        if (send_deauth && current_nvs->sta_pwr_reset && !peer->pmf_enabled) {
            send_deauth = 0;
            ieee80211_send_mgmt(peer, 192, 3);
        }
        pm_on_coex_schm_status_config(2);

        if (old <= NET80211_S_SCAN) {
            unsigned mode = connection_mode();
            if (mode != 1)
                change_mode(mode, 1);
            ieee80211_send_mgmt(peer, 176, 1);
        } else if (old <= NET80211_S_ASSOC) {
            if (tag == 176 ||
                (tag == 192 && code <= 16 && ((0x103d1u >> code) & 1u)))
                ieee80211_send_mgmt(peer, 176, 1);
        } else if (old == NET80211_S_RUN) {
            if (tag == 176) {
                ieee80211_send_mgmt(peer, 176, 1);
                LWORD(sta->state) = old;
            } else if (tag == 160 || tag == 192) {
                if (!WORD(g_misc_nvs, 8))
                    change_mode(connection_mode(), 2);
                LOG("stop beacon/connect timer, send disconnect event, reason=%d", (unsigned)code);
                stop_probe(sta);
                finish_timer(sta->beacon_timer);
                finish_timer(sta->mlme_timer);
                pm_on_coex_schm_status_config(0);
                cnx_sta_leave(sta, peer);
                event->reason = code;
                fill_disconnect_event(event, sta, nvs);
                wifi_log(1, 36, 4, "Send disconnect event, reason=%d", (int)event->reason);
                report_reason(event->reason);
                wifi_event_post(NET80211_WIFI_EVENT_STA_DISCONNECTED, event, sizeof *event);
            }
        } else {
            return 0;
        }

        coex_restart_if_enabled();
        replace_timer_callback(sta->mlme_timer, cnx_auth_timeout);
        if (g_ic.sta_security.dot11_authmode == NET80211_DOT11_AUTH_SAE) {
            LOG("start %dms AUTH timer", 4000u);
            SLOT(_timer_arm)(sta->mlme_timer, 4000, 0);
        } else if (mesh_nonroot()) {
            uint32_t logged_timeout = mesh_sta_auth_expire_time();
            void (*arm)(void *, uint32_t, bool);
            uint32_t timeout;

            LOG("start %dms AUTH timer", logged_timeout);
            arm = SLOT(_timer_arm);
            timeout = mesh_sta_auth_expire_time();
            arm(sta->mlme_timer, timeout, 0);
        } else {
            LOG("start %dms AUTH timer", 1000u);
            SLOT(_timer_arm)(sta->mlme_timer, 1000, 0);
        }
        return 0;

    case NET80211_S_ASSOC:
        pm_on_coex_schm_status_config(2);
        coex_restart_if_enabled();
        if (old == NET80211_S_RUN || old == NET80211_S_SLEEP)
            ieee80211_send_mgmt(peer, 32, 0);
        else if (old == NET80211_S_AUTH || old == NET80211_S_ASSOC)
            ieee80211_send_mgmt(peer, 0, 0);
        else
            return 0;

        replace_timer_callback(sta->mlme_timer, cnx_assoc_timeout);
        LOG("restart connect %dms timer for assoc", 1000u);
        SLOT(_timer_arm)(sta->mlme_timer, 1000, 0);
        return 0;

    case NET80211_S_RUN:
        if (old == NET80211_S_AUTH || old == NET80211_S_ASSOC) {
            if (connection_mode() == 4)
                change_mode(4, 1);
            cnx_sta_associated(sta, peer, arg == 16);
            if ((uint8_t)(g_ic.sta_security.dot11_authmode - 1) <= 1) {
                cnx_auth_done();
            } else {
                uint8_t *security;

                replace_timer_callback(send_wake_null_timer, send_wake_null_timeout);
                SLOT(_timer_arm)(send_wake_null_timer, 300, 0);
                peer->security_protocol = 1;
                pm_on_coex_schm_status_config(2);
                coex_restart_if_enabled();

                if (g_ic.sta_security.dot11_authmode != 7 && (uint8_t)(g_ic.sta_security.authmode - NET80211_AUTH_WAPI_PSK) > 1)
                    return 0;

                peer->security_protocol = 2;
                security = PTR(&ic->wapi_cb, 0);
                if (security) {
                    security_begin_t begin =
                        (security_begin_t)(uintptr_t)WORD(security, 20);
                    if (begin)
                        begin();
                }
                security = PTR(&ic->wapi_cb, 0);
                if (security) {
                    security_password_t set_password =
                        (security_password_t)(uintptr_t)WORD(security, 24);
                    if (set_password)
                        set_password(wifi_sta_get_prof_password(), 0);
                }
            }
        }
        return 0;

    default:
        return 0;
    }
}
