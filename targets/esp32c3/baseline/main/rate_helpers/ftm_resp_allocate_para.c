/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ftm.h"

extern void ftm_resp_get_burst_slot(uint8_t *);
extern uint32_t ftm_burst_dur_to_usec(uint8_t);
extern void *chm_get_home_channel(void);

/*
 * Derive the responder's burst parameters from the initiator's FTM
 * Parameters. Returns -1 when the request cannot be served.
 */
int ftm_resp_allocate_para(struct ftm_resp_session *resp,
                           const struct ieee80211_ftm_params *para)
{
    ftm_resp_get_burst_slot(&resp->burst_slot);

    const uint8_t flags = para->asap;
    const uint8_t burst = para->burst;

    resp->asap = (uint8_t)((flags & FTM_ASAP) != 0);

    uint8_t exponent = burst & FTM_BURST_EXP_MASK;
    if (exponent == FTM_BURST_EXP_NO_PREF)
        exponent = 2;
    resp->bursts_exp = exponent;
    resp->bursts_left = UINT32_C(1) << exponent;

    uint16_t period = (uint16_t)((uint32_t)para->burst_period[1] << 8);
    period |= para->burst_period[0];
    resp->burst_period = period != 0 ? period : 1;

    const uint8_t duration_code =
        (burst & FTM_BURST_DUR_MASK) == FTM_BURST_DUR_MASK
            ? 9u : (uint8_t)(para->burst >> FTM_BURST_DUR_SHIFT);
    resp->burst_duration = duration_code;

    const uint8_t requested_spacing = para->min_delta_ftm;
    const uint32_t duration = ftm_burst_dur_to_usec(duration_code);

    if ((flags & FTM_PER_BURST_MASK) != 0) {
        const uint32_t count = para->asap >> FTM_PER_BURST_SHIFT;
        if (requested_spacing != 0) {
            const uint32_t spacing_us = (uint32_t)requested_spacing * 100u;
            if (duration < count * spacing_us)
                return -1;

            resp->ftms_per_burst = count;
            resp->ftms_left = count;
            resp->min_delta_ftm = requested_spacing;
            resp->min_delta_us = spacing_us;
        } else {
            /* RV32 DIVU returns all ones for a zero divisor. */
            const uint32_t divisor = count * 200u;
            const uint8_t spacing = (uint8_t)(
                divisor != 0 ? duration / divisor : UINT32_MAX);
            resp->min_delta_ftm = spacing;
            if (spacing == 0)
                return -1;

            resp->min_delta_us = (uint32_t)spacing * 100u;
            resp->ftms_per_burst = count;
            resp->ftms_left = count;
        }
    } else if (requested_spacing != 0) {
        const uint32_t spacing_us = (uint32_t)requested_spacing * 100u;
        uint32_t count = (duration / spacing_us) >> 1;
        if (count > 31u)
            count = 31u;

        resp->ftms_per_burst = count;
        resp->ftms_left = count;
        resp->min_delta_us = spacing_us;
    } else {
        const uint8_t spacing = (uint8_t)(duration / 800u);
        resp->min_delta_ftm = spacing;
        if (spacing == 0)
            return -1;

        resp->min_delta_us = (uint32_t)spacing * 100u;
        resp->ftms_per_burst = 8u;
        resp->ftms_left = 8u;
    }

    /*
     * A 40 MHz format is kept only when the home channel has a usable
     * secondary channel (above: primary 1-9, below: primary 5-13).
     */
    uint8_t format = (uint8_t)(para->format_bw >> FTM_FORMAT_BW_SHIFT);
    if (format == 11u || format == 12u) {
        /* Each test uses a fresh home-channel lookup. */
        if ((((const uint8_t *)chm_get_home_channel())[1] == 1u &&
             ((const uint8_t *)chm_get_home_channel())[0] != 0u &&
             ((const uint8_t *)chm_get_home_channel())[0] <= 9u) ||
            (((const uint8_t *)chm_get_home_channel())[1] == 2u &&
             ((const uint8_t *)chm_get_home_channel())[0] > 4u &&
             ((const uint8_t *)chm_get_home_channel())[0] <= 13u)) {
            resp->use_ht40 = 1;
            format = (uint8_t)(para->format_bw >> FTM_FORMAT_BW_SHIFT);
        } else {
            format = 9;
        }
    }

    resp->format_bw = format;
    return 0;
}
