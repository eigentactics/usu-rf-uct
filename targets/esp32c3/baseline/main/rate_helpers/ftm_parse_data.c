/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

extern int64_t __divdi3(int64_t, int64_t);
extern int64_t __moddi3(int64_t, int64_t);

/*
 * Validate the initiator's measurements, compute each RTT
 * ((t4 - t1) - (t3 - t2), UINT32_MAX for a rejected entry) and the mean RTT,
 * and hand the entries over as the session report (g_ftm_report_data).
 * Returns an enum ftm_status.
 */
int ftm_parse_data(void)
{
    struct ftm_initiator_session *session = s_ftm_initiator;
    struct ftm_report_entry *samples = session->report;
    if (samples == NULL) {
        wifi_log(1, 2, 1, "FTM report data is NULL!");
        return FTM_STATUS_NO_VALID_MSMT;
    }

    uint32_t limit = session->msmt_count - 1u;
    uint32_t accepted = 0;
    uint32_t rssi_sum = 0;
    uint64_t rtt_sum = 0;

    struct ftm_report_entry *sample = samples;
    for (uint32_t i = 0; i < limit; ++i, ++sample) {
        uint64_t t1 = sample->t1;
        if (t1 == 0)
            goto reject;
        uint64_t t2 = sample->t2;
        if (t2 == 0)
            goto reject;
        uint64_t t3 = sample->t3;
        if (t3 == 0)
            goto reject;
        uint64_t t4 = sample->t4;
        if (t4 == 0 || t4 < t1)
            goto reject;
        if (t2 > t3 && t2 - t3 > UINT64_C(12496))
            goto reject;

        /*
         * Retail bounds: a turnaround (t2 - t3) of at most 12496 pSec and an
         * RTT in [-24992, 10000000] pSec. Unsigned arithmetic preserves the
         * RV32 register-pair wraparound.
         */
        uint64_t rtt = t4 + t2 - t1 - t3;
        if (rtt > UINT64_C(10000000) && rtt < UINT64_MAX - UINT64_C(24991))
            goto reject;

        sample->rtt = (uint32_t)rtt;
        rtt_sum += rtt;
        rssi_sum += (uint32_t)(int32_t)sample->rssi;
        ++accepted;
        continue;

    reject:
        sample->rtt = UINT32_MAX;
    }

    if (session->report_count == 0) {
        wifi_log(1, 2, 1, "No FTM Measurements received from responder!");
        g_osi_funcs_p->_free(session->report);
        session->report = NULL;
        return FTM_STATUS_NO_VALID_MSMT;
    }

    struct ftm_report_entry *old_report = g_ftm_report_data;
    if (old_report != NULL)
        g_osi_funcs_p->_free(old_report);

    unsigned report_count = session->report_count;
    g_ftm_report_data = samples;
    session->report = NULL;
    g_ftm_report_num_entries = (uint8_t)report_count;

    if (accepted == 0) {
        wifi_log(1, 2, 1, "No valid FTM Measurements found out of %d received measurements!", report_count);
        g_osi_funcs_p->_free(g_ftm_report_data);
        g_ftm_report_data = NULL;
        return FTM_STATUS_NO_VALID_MSMT;
    }

    int32_t count = (int32_t)accepted;
    int32_t mean_rssi = (int32_t)rssi_sum / count;
    int64_t nonnegative_sum = rtt_sum <= (uint64_t)INT64_MAX
                            ? (int64_t)rtt_sum : 0;
    int64_t mean_ps = __divdi3(nonnegative_sum, count);
    int64_t mean_ns = __divdi3(mean_ps, 1000);
    int64_t remainder_ps = __moddi3(mean_ps, 1000);

    wifi_log(5, 0x2000u, 2, "FTM session ends with %d valid readings out of %d readings received, Avg raw RTT: %lld.%lld nSec, Avg RSSI: %d",
             (unsigned)accepted, report_count, (long long)mean_ns,
             (long long)remainder_ps, (int)mean_rssi);
    session->rtt_raw = (uint32_t)mean_ns;
    return FTM_STATUS_SUCCESS;
}
