/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void *chm_get_current_channel(void);
extern int ftm_get_phy_comp(uint32_t, void *, uint8_t);
extern uint32_t ftm_burst_dur_to_usec(uint8_t);
extern void ftm_request_timeout(void *);
extern void ftm_send_request(void *);

static uint32_t load_u16_le(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static void stop_timer(void *timer)
{
    g_osi_funcs_p->_timer_disarm(timer);
    g_osi_funcs_p->_timer_done(timer);
}

/*
 * Accept the responder's FTM Parameters (status "successful"): allocate the
 * report, work out when the first burst starts from the partial TSF, and
 * arm ftmr_timer (non-ASAP) or the request expiry timer (ASAP). timestamp
 * is the responder TSF from the FTM Synchronization Information element.
 */
int ftm_initiator_process_resp(const struct ieee80211_ftm_params *resp,
                               uint32_t timestamp)
{
    struct ftm_initiator_session *s = s_ftm_initiator;

    memcpy(&s->resp_params, resp, sizeof s->resp_params);

    /* The responder declined the 40 MHz formats. */
    if (s->use_ht40 != 0 &&
        (uint8_t)((resp->format_bw >> FTM_FORMAT_BW_SHIFT) - FTM_FORMAT_HT_MIXED_40) > 1) {
        s->use_ht40 = 0;
        void *channel = chm_get_current_channel();
        s->phy_comp = ftm_get_phy_comp(0, channel, 0);
    }

    /* Partial TSF: bits 10-25 of the TSF at which the first burst starts. */
    uint32_t partial_tsf = load_u16_le(resp->partial_tsf);
    if (partial_tsf == 0) {
        s->start_delay_us = 200000u;
    } else {
        uint32_t delta = (uint16_t)(partial_tsf - (timestamp >> 10));
        if ((resp->asap & FTM_ASAP) == 0) {
            if (delta <= 0xf7ffu)
                s->start_delay_us = delta << 10;
        } else if (delta > 0xf7ffu) {
            s->tsf_offset_us = (0x10000u - delta) << 10;
        }
    }

    stop_timer(ftm_req_expiry_timer);

    /* RV32 register shifts use only the low five bits of the count. */
    uint32_t shift = s->bursts_exp & 31u;
    struct ftm_report_entry *report = s->report;
    s->bursts_left = UINT32_C(1) << shift;
    s->msmt_count = (uint32_t)(resp->asap >> FTM_PER_BURST_SHIFT) << shift;

    if (report != NULL) {
        g_osi_funcs_p->_free(report);
        s->report = NULL;
    }

    report = g_osi_funcs_p->_wifi_zalloc(
        (size_t)(s->msmt_count * (uint32_t)sizeof *report));
    s->report = report;
    if (report == NULL) {
        wifi_log(1, 2, 1, "Failed to allocate for FTM report!");
        return ESP_ERR_NO_MEM;
    }

    if (s->bursts_exp != 0) {
        uint8_t duration_code = resp->burst >> FTM_BURST_DUR_SHIFT;
        uint32_t period = load_u16_le(resp->burst_period);
        uint32_t duration = ftm_burst_dur_to_usec(duration_code);
        if (period * UINT32_C(100000) < duration) {
            wifi_log(1, 32, 1, "Invalid Burst Period(%d), Burst Duration(%d) configuration!", (int)period, (int)duration_code);
            period = 2;
        }
        s->burst_period = period;
    }

    s->burst_duration_us = ftm_burst_dur_to_usec(resp->burst >> FTM_BURST_DUR_SHIFT);

    if (s->asap != 0 && s->bursts_exp == 0) {
        g_osi_funcs_p->_timer_setfn(ftm_req_expiry_timer,
                                    (void *)ftm_request_timeout, s);
        g_osi_funcs_p->_timer_arm_us(ftm_req_expiry_timer,
                                     s->burst_duration_us, 0);
        s->bursts_left -= UINT32_C(1);
        wifi_log(5, 0x2000, 2, "Starting FTM session with %02x:%02x:%02x:%02x:%02x:%02x",
                 (unsigned)s->peer[0], (unsigned)s->peer[1], (unsigned)s->peer[2],
                 (unsigned)s->peer[3], (unsigned)s->peer[4], (unsigned)s->peer[5]);
    } else {
        uint32_t delay;
        if (s->asap == 0) {
            delay = s->start_delay_us;
        } else {
            delay = load_u16_le(resp->burst_period) * UINT32_C(100000);
            uint32_t offset = s->tsf_offset_us;
            if (offset < delay)
                delay -= offset;
        }

        stop_timer(ftmr_timer);
        if (delay > UINT32_C(30000000)) {
            wifi_log(5, 0x2000, 2, "Start time delay for FTM too high! (%u uSec)",
                     (unsigned)delay);
            s_ftm_initiator->state = FTM_INITIATOR_IDLE;
            return ESP_FAIL;
        }

        wifi_log(5, 0x2000, 2,
                 "Starting FTM session with %02x:%02x:%02x:%02x:%02x:%02x in %u mSec",
                 (unsigned)s->peer[0], (unsigned)s->peer[1], (unsigned)s->peer[2],
                 (unsigned)s->peer[3], (unsigned)s->peer[4], (unsigned)s->peer[5],
                 (unsigned)(delay / 1000u));
        g_osi_funcs_p->_timer_setfn(ftmr_timer, (void *)ftm_send_request, s);
        g_osi_funcs_p->_timer_arm_us(ftmr_timer, delay, 0);
    }

    const char *mode = s->asap != 0 ? "ASAP" : "non-ASAP";
    wifi_log(5, 0x2000, 2,
             "Mode: %s, Bursts: %d, FTM's per burst: %d, Burst Period: %dmSec, Burst Duration: %duSec",
             mode, (unsigned)(UINT32_C(1) << (s->bursts_exp & 31u)),
             (unsigned)s->ftms_per_burst,
             (unsigned)(s->burst_period * UINT32_C(100)),
             (unsigned)s->burst_duration_us);

    s_ftm_initiator->state = FTM_INITIATOR_RUNNING;
    return 0;
}
