/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/chm.h"
#include "net80211/ic.h"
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
extern void offchan_txop_end(void *, uint32_t);
extern void offchan_action_tx_sess_handler(struct offchan_tx_session *, uint32_t);

static void clear_offchan_ctx(void)
{
    /* Keep the external call even when the compiler can inline memset. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    clear(&g_offchan_ctx, 0, sizeof g_offchan_ctx);
}

int offchan_action_tx_req(struct offchan_action_tx_req *req, uint8_t trigger)
{
    uint32_t type = req->type;
    const struct net80211_vap *sta = net80211_sta_vap();
    uint8_t channel = req->channel;
    uint32_t sec_channel = req->sec_channel;
    uint32_t wait_time_ms = req->wait_time_ms;

    if (type == OFFCHAN_TX_CANCEL) {
        if ((void *)g_chm->lock_cancel_cb == (void *)offchan_txop_end)
            chm_cancel_op();
        return ESP_OK;
    }

    if (type != OFFCHAN_TX_REQ && type != OFFCHAN_TX_CONNECTING_REQ) {
        wifi_log(1, 2, 1, "Unknown type of action");
        return ESP_FAIL;
    }

    if (wifi_check_chan_param(channel, sec_channel) == 0) {
        wifi_log(1, 2, 1, "Offchan TX channel validation failed: primary=%d second=%d",
                 (unsigned)channel, (unsigned)sec_channel);
        return ESP_ERR_INVALID_ARG;
    }

    if (wait_time_ms == 0) {
        wifi_log(1, 2, 1, "Offchan action tx wait_time_ms cannot be zero");
        return ESP_ERR_INVALID_ARG;
    }

    if (type == OFFCHAN_TX_REQ && req->ifx == 0 && sta != NULL && sta->connect_status == 1) {
        wifi_log(1, 4, 1, "Do not req offchan action tx when sta is connecting, return error");
        return ESP_FAIL;
    }

    struct offchan_tx_session *session = g_osi_funcs_p->_wifi_zalloc(sizeof *session);
    if (session == NULL) {
        wifi_log(1, 2, 1, "failed to allocate memory during offchan action tx");
        return ESP_ERR_NO_MEM;
    }

    struct offchan_action_tx_req *copy =
        g_osi_funcs_p->_wifi_zalloc((size_t)req->data_len + sizeof *req);
    if (copy == NULL) {
        wifi_log(1, 2, 1, "failed to allocate memory for offchan action tx req");
        g_osi_funcs_p->_free(session);
        return ESP_ERR_NO_MEM;
    }

    if (chm_acquire_lock(3, (void *)(uintptr_t)offchan_txop_end, copy) != 0) {
        wifi_log(1, 2, 1, "fail to get chan lock");
        g_osi_funcs_p->_free(session);
        g_osi_funcs_p->_free(copy);
        return ESP_FAIL;
    }

    const uint8_t *da = req->dest_mac;
    wifi_log(1, 2, 4, "Send frame on channel %d(%d) to %02x:%02x:%02x:%02x:%02x:%02x\n",
             (unsigned)channel, (unsigned)sec_channel, (unsigned)da[0], (unsigned)da[1],
             (unsigned)da[2], (unsigned)da[3], (unsigned)da[4], (unsigned)da[5]);

    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
    copy_bytes(copy, req, (size_t)req->data_len + sizeof *req);

    uint8_t op_id = (uint8_t)(g_offchan_current_op_id + 1u);
    copy->op_id = op_id;
    g_offchan_current_op_id = op_id;
    clear_offchan_ctx();

    g_offchan_ctx.context = copy->rx_cb;
    uint32_t ifx = copy->ifx;
    g_offchan_ctx.trigger = trigger;
    req->op_id = op_id;
    g_offchan_ctx.ifx = ifx;
    g_offchan_ctx.op_id = op_id;
    g_offchan_ctx.sec_channel = sec_channel;
    g_offchan_ctx.channel = channel;
    g_offchan_packet_lifetime = wait_time_ms;

    session->req = copy;
    session->channel = channel;
    session->sec_channel = sec_channel;
    session->wait_time_ms = wait_time_ms;

    uint8_t *current = chm_get_current_channel();
    g_offchan_ctx.on_channel = (uint8_t)(current[0] == channel);
    pm_wake_up();

    /* The original rereads the same channel object after waking. */
    if (current[0] == channel) {
        offchan_action_tx_sess_handler(session, 0);
        return ESP_OK;
    }

    int ready = pm_offchan_ready_or_defer(
        (void *)(uintptr_t)offchan_action_tx_sess_handler, session);

    if (ready == 0)
        offchan_action_tx_sess_handler(session, 0);

    if (ready != 2)
        return ESP_OK;

    wifi_log(1, 2, 1, "fail to go offchannel");
    g_osi_funcs_p->_free(session);
    g_osi_funcs_p->_free(copy);
    chm_release_lock();
    pm_wake_done();
    clear_offchan_ctx();
    g_offchan_packet_lifetime = 0;
    return ESP_FAIL;
}
