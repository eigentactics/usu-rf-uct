/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/chm.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/offchan.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_check_chan_param(uint8_t, uint32_t);
extern int chm_acquire_lock(uint32_t, void *, void *);
extern void chm_release_lock(void);
extern void chm_cancel_op(void);
extern uint8_t *chm_get_current_channel(void);
extern void pm_wake_up(void);
extern void pm_wake_done(void);
extern int pm_offchan_ready_or_defer(void *, void *);
extern void roc_op_end(void *, uint32_t);
extern void roc_sess_handler(struct offchan_roc_session *, uint32_t);

int offchan_roc_req(struct offchan_roc_req *req, uint8_t trigger)
{
    const struct net80211_vap *sta = net80211_sta_vap();
    uint32_t type = req->type;

    if (type != OFFCHAN_ROC_REQ && type != OFFCHAN_ROC_CONNECTING_REQ) {
        if (type == OFFCHAN_ROC_CANCEL) {
            if ((void *)g_chm->lock_cancel_cb == (void *)roc_op_end)
                chm_cancel_op();
            return ESP_OK;
        }
        wifi_log(1, 2, 1, "Unknown ROC action");
        return ESP_FAIL;
    }

    if (wifi_check_chan_param(req->channel, req->sec_channel) == 0) {
        wifi_log(1, 2, 1, "ROC channel validation failed: primary=%d second=%d",
                 (unsigned)req->channel, (unsigned)req->sec_channel);
        return ESP_ERR_INVALID_ARG;
    }
    if (req->wait_time_ms == 0) {
        wifi_log(1, 2, 1, "ROC wait_time_ms cannot be zero");
        return ESP_ERR_INVALID_ARG;
    }
    if (req->allow_broadcast != 0 && g_wifi_nvs->opmode == 3) {
        wifi_log(1, 2, 1, "allow_broadcast flag is not supported with AP+STA mode");
        return ESP_ERR_INVALID_ARG;
    }
    if (req->type != OFFCHAN_ROC_CONNECTING_REQ && req->ifx == 0 &&
        sta != NULL && sta->connect_status == 1) {
        wifi_log(1, 4, 1, "Do not go offchannel when sta is connecting, return error");
        return ESP_FAIL;
    }

    if (chm_acquire_lock(3, (void *)(uintptr_t)roc_op_end, NULL) != 0) {
        wifi_log(1, 2, 1, "fail to get chan lock");
        return ESP_FAIL;
    }

    struct offchan_roc_session *session = g_osi_funcs_p->_wifi_zalloc(sizeof *session);
    if (session == NULL) {
        wifi_log(1, 2, 1, "failed to allocate memory during roc");
        chm_release_lock();
        return ESP_ERR_NO_MEM;
    }

    uint8_t id = (uint8_t)(g_offchan_current_op_id + 1u);
    void *log_done_cb = req->done_cb;
    uint8_t log_channel = req->channel;
    g_offchan_current_op_id = id;
    uint32_t log_wait = req->wait_time_ms;
    req->op_id = id;
    wifi_log(1, 2, 4, "Listen on channel %d for %d mSec with id %d and done_cb as %d",
             (unsigned)log_channel, (unsigned)log_wait,
             (unsigned)id, (unsigned)(uintptr_t)log_done_cb);

    memset(&g_offchan_ctx, 0, sizeof g_offchan_ctx);

    uint32_t ifx = req->ifx;
    void *rx_cb = req->rx_cb;
    g_offchan_ctx.ifx = ifx;
    uint8_t op_id = req->op_id;
    uint8_t allow_broadcast = req->allow_broadcast;
    g_offchan_ctx.context = rx_cb;
    g_offchan_ctx.op_id = op_id;
    g_offchan_ctx.done_cb = req->done_cb;

    uint8_t channel = req->channel;
    uint32_t sec_channel = req->sec_channel;
    g_offchan_ctx.trigger = trigger;
    g_offchan_ctx.allow_broadcast = allow_broadcast;
    g_offchan_ctx.sec_channel = sec_channel;
    g_offchan_ctx.channel = channel;

    session->channel = channel;
    uint32_t wait_time_ms = req->wait_time_ms;
    session->rx_cb = rx_cb;
    session->sec_channel = sec_channel;
    session->wait_time_ms = wait_time_ms;

    uint8_t *current = chm_get_current_channel();
    g_offchan_ctx.on_channel = (uint8_t)(current[0] == req->channel);
    pm_wake_up();

    int ready_result = 0;
    if (current[0] != req->channel) {
        ready_result = pm_offchan_ready_or_defer(
            (void *)(uintptr_t)roc_sess_handler, session);
    }
    if (ready_result == 0) {
        roc_sess_handler(session, 0);
        return ESP_OK;
    }
    if (ready_result != 2)
        return ESP_OK;

    g_osi_funcs_p->_free(session);
    chm_release_lock();
    pm_wake_done();
    memset(&g_offchan_ctx, 0, sizeof g_offchan_ctx);
    wifi_log(1, 2, 1, "fail to go offchannel");
    return ESP_FAIL;
}
