/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

/*
 * esp_wifi_ftm_get_report(): copy up to requested_entries report entries
 * to dst and release the report. A NULL dst only releases it.
 */
int ftm_initiator_get_report_local(struct ftm_report_entry *dst,
                                   uint8_t requested_entries)
{
    if (dst != NULL && requested_entries == 0)
        return -1;

    struct ftm_report_entry *report = g_ftm_report_data;
    if (report == NULL)
        return dst == NULL ? 0 : -1;

    if (dst != NULL) {
        uint8_t entries = g_ftm_report_num_entries;
        if (requested_entries < entries)
            entries = requested_entries;

        memcpy(dst, report, (size_t)entries * sizeof *report);
    }

    void (*release)(void *) = g_osi_funcs_p->_free;
    release(report);
    g_ftm_report_data = NULL;
    return 0;
}
