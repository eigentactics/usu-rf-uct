/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ftm.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Hardware timestamps count 1562.5 pSec ticks; convert them to pSec. */
static uint64_t timestamp_to_psec(uint64_t timestamp)
{
    return timestamp * UINT64_C(1562) + (timestamp >> 1);
}

/*
 * Initiator timestamp callback (ic_register_ftm_callbacks): t2 is the
 * arrival of the FTM with this dialog token, t3 the departure of its ACK.
 * An RSSI of 127 means none was measured.
 */
void ftm_record_t2t3_cb(void *unused, uint8_t token, uint64_t t2,
                        uint64_t t3, int8_t rssi)
{
    struct ftm_initiator_session *session = s_ftm_initiator;
    uint8_t first_token;
    uint32_t index;

    (void)unused;
    if (session == NULL || token == 0)
        return;

    struct ftm_report_entry *records = session->report;
    if (records == NULL)
        return;

    if (session->asap == 0 && session->state != FTM_INITIATOR_RUNNING)
        return;

    first_token = session->first_token;
    if (first_token == 0) {
        session->first_token = token;
        index = 0;
    } else {
        index = (uint8_t)(token - first_token);
    }

    if (index >= session->msmt_count) {
        wifi_log(1, 32, 2, "FTM measurement index %d exceeds total count %d", (int)index, (int)session->msmt_count);
        return;
    }

    t3 += (uint32_t)session->phy_comp;
    struct ftm_report_entry *record = &records[index];
    record->t2 = timestamp_to_psec(t2);
    record->t3 = timestamp_to_psec(t3);
    if (rssi != 127)
        record->rssi = rssi;
}
