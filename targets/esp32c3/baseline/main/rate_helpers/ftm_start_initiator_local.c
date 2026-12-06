/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ftm.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ftm_initiator_session_abort(uint32_t);
extern int ftm_initiator_start_session(struct ftm_initiator_session *);
extern int ieee80211_sta_is_connected(void);
extern void ic_rx_disable_bssid_check(uint32_t);
extern void *chm_get_home_channel(void);
extern uint32_t chm_get_band_from_chan(uint8_t);
extern void chm_set_snd_chan(void *);
extern void chm_set_home_channel(void *);
extern void chm_set_current_channel(void *);

static int compare_peer(const uint8_t *a, const uint8_t *b)
{
    int (*volatile compare)(const void *, const void *, size_t) = memcmp;
    return compare(a, b, 6);
}

static void copy_peer(uint8_t *dst, const uint8_t *src)
{
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(dst, src, 6);
}

/* An HT40 secondary channel fits: above for primary 1-9, below for 5-13. */
static int secondary_fits(uint8_t primary, uint8_t secondary)
{
    if (secondary == WIFI_SECOND_CHAN_ABOVE)
        return (unsigned)primary - 1u < 9u;
    if (secondary == WIFI_SECOND_CHAN_BELOW)
        return (unsigned)primary - 5u < 9u;
    return 0;
}

static void use_matching_secondary(struct ftm_initiator_session *session,
                                   uint8_t primary, uint8_t secondary)
{
    if (secondary_fits(primary, secondary)) {
        session->use_ht40 = 1;
        session->second_channel = secondary;
    }
}

/* The responder is on another channel: one ASAP burst of 8 off-channel. */
static void use_other_channel(struct ftm_initiator_session *session,
                              uint8_t primary)
{
    session->asap = 1;
    session->offchan = 1;
    session->ftms_per_burst = 8;
    session->bursts_exp = 0;
    session->burst_period = 0;
    session->burst_duration = 10;
    session->channel = primary;
}

/* esp_wifi_ftm_initiate_session(), after ftm_validate_initiator_config(). */
int ftm_start_initiator_local(const struct ftm_initiator_cfg *config)
{
    struct net80211_vap *iface = (struct net80211_vap *)g_ic.sta_vif;
    struct ftm_initiator_session *session;
    struct net80211_node *session_node;
    uint32_t burst_exponent, frames_per_burst;
    int result;

    if (iface == NULL) {
        wifi_log(1, 2, 1, "STA is not created!");
        result = ESP_FAIL;
        goto fail;
    }

    session_node = iface->bcast_node;
    if (g_ftm_report_data != NULL) {
        g_osi_funcs_p->_free(g_ftm_report_data);
        g_ftm_report_data = NULL;
    }
    if (s_ftm_initiator != NULL)
        ftm_initiator_session_abort(FTM_STATUS_USER_TERM);

    session = g_osi_funcs_p->_wifi_zalloc(sizeof *session);
    s_ftm_initiator = session;
    if (session == NULL) {
        wifi_log(1, 2, 1, "Failed to allocate for FTM Initiator session");
        result = ESP_ERR_NO_MEM;
        goto fail;
    }

    /* frm_count = (1 << bursts exponent) * FTMs per burst; 0 = no preference. */
    switch (config->frm_count) {
    case 0:  burst_exponent = FTM_BURST_EXP_NO_PREF; frames_per_burst = 0; break;
    case 8:  burst_exponent = 0;  frames_per_burst = 8; break;
    case 16: burst_exponent = 1;  frames_per_burst = 8; break;
    case 24: burst_exponent = 2;  frames_per_burst = 6; break;
    case 32: burst_exponent = 3;  frames_per_burst = 4; break;
    case 64: burst_exponent = 3;  frames_per_burst = 8; break;
    default:
        wifi_log(5, 0x2000, 2, "Invalid value(%d) for Frm Count, Valid options - 0/8/16/24/32/64", (int)config->frm_count);
        result = ESP_ERR_INVALID_ARG;
        goto fail;
    }
    session->bursts_exp = burst_exponent;
    session->ftms_per_burst = frames_per_burst;
    if (burst_exponent == 0)
        session->asap = 1;

    /* burst_period is read as two bytes (the retail code does not assume alignment). */
    const uint8_t *period = (const uint8_t *)&config->burst_period;
    uint32_t burst_period = (uint32_t)period[0] | ((uint32_t)period[1] << 8);
    session->second_channel = WIFI_SECOND_CHAN_NONE;
    session->burst_period = burst_period;

    if (ieee80211_sta_is_connected()) {
        _Alignas(4) const uint8_t zero_peer[6] = {0};
        uint32_t other_iface = (struct net80211_vap *)g_ic.sta_vif != iface;
        const struct net80211_node *bss = iface->bss;
        ic_rx_disable_bssid_check(other_iface);

        uint8_t primary = bss->chan[0];
        session->channel = primary;
        const uint8_t *associated_peer = iface->bssid;
        if (compare_peer(config->resp_mac, zero_peer) == 0 ||
            compare_peer(config->resp_mac, associated_peer) == 0) {
            copy_peer(session->peer, associated_peer);
            uint8_t secondary = bss->chan[1];
            if (secondary == WIFI_SECOND_CHAN_ABOVE ||
                secondary == WIFI_SECOND_CHAN_BELOW)
                use_matching_secondary(session, bss->chan[0], secondary);
        } else {
            uint8_t requested = config->channel;
            if (requested != primary)
                use_other_channel(session, requested);
            else
                use_matching_secondary(session, primary, bss->chan[1]);
            copy_peer(session->peer, config->resp_mac);
        }
    } else {
        const uint8_t *home = chm_get_home_channel();
        uint8_t primary = home[0];
        session->channel = primary;
        uint8_t requested = config->channel;

        if (g_wifi_nvs->opmode == WIFI_MODE_APSTA) {
            if (requested != primary)
                use_other_channel(session, requested);
            else
                use_matching_secondary(session, primary, home[1]);
        } else {
            _Alignas(4) uint8_t channel[2] = {requested, 0};
            uint32_t band = chm_get_band_from_chan(requested);
            if (g_ic.sta_phybw[band == WIFI_BAND_2G ? 0 : 1] == WIFI_BW40) {
                chm_set_snd_chan(channel);
                uint8_t secondary = channel[1];
                session->use_ht40 = (uint8_t)secondary_fits(channel[0], secondary);
                session->second_channel = secondary;
            }
            chm_set_home_channel(channel);
            chm_set_current_channel(channel);
        }
        copy_peer(session->peer, config->resp_mac);
    }

    session->ni = session_node;
    result = ftm_initiator_start_session(session);
    if (result == 0)
        return 0;

fail:
    if (s_ftm_initiator != NULL) {
        g_osi_funcs_p->_free(s_ftm_initiator);
        s_ftm_initiator = NULL;
    }
    return result;
}
