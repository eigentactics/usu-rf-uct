/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pp.h"

extern uint32_t pm_coex_reconnect_policy(void);
extern uint32_t chm_get_current_band(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint32_t request_event(uint32_t event, uint32_t *duration)
{
    g_osi_funcs_p->_coex_event_duration_get(event, duration);
    return g_osi_funcs_p->_coex_wifi_request(event, 0, *duration);
}

uint32_t pp_coex_tx_request(struct esf_buf *tx)
{
    const uint8_t *frame = tx->desc->buf;
    uint32_t duration = 0;
    uint32_t fc = frame[0];
    uint32_t type = fc & PP_FC0_TYPE_MASK;
    uint32_t subtype = fc & PP_FC0_SUBTYPE_MASK;

    if (type == PP_FC0_TYPE_MGMT) {
        if (subtype == PP_FC0_SUBTYPE_BEACON)
            return request_event(PP_COEX_EVENT_BEACON, &duration);

        if (subtype == PP_FC0_SUBTYPE_DISASSOC ||
            subtype == PP_FC0_SUBTYPE_DEAUTH)
            return request_event(PP_COEX_EVENT_MGMT_DISCONNECT, &duration);

        if (subtype == PP_FC0_SUBTYPE_PROBE_REQ) {
            if (pm_coex_reconnect_policy() == 0) {
                uint32_t band = chm_get_current_band();
                if (band != 2)
                    return band;
            }
            return request_event(PP_COEX_EVENT_PROBE_REQ, &duration);
        }
    } else if (type == PP_FC0_TYPE_DATA &&
               (fc & PP_FC0_DATA_NULL_MASK) == PP_FC0_DATA_NULL) {
        return request_event(PP_COEX_EVENT_NULL_DATA, &duration);
    }

    struct esf_txdesc *meta = tx->txdesc;
    if ((meta->word0 & 4u) == 0 &&
        (type != PP_FC0_TYPE_MGMT ||
         ((fc & 0xd0u) != 0 && subtype != 0xb0u)))
        return (uint32_t)(uintptr_t)tx;

    if (pm_coex_reconnect_policy() == 0)
        return 0;

    (void)request_event(PP_COEX_EVENT_OTHER_TX, &duration);

    meta = tx->txdesc;
    uint32_t result = g_osi_funcs_p->_coex_pti_get(
        PP_COEX_EVENT_OTHER_TX, (uint8_t *)meta + 32);

    meta = tx->txdesc;
    *(alias_u16 *)((uint8_t *)meta + 34) = 4000;
    return result;
}
