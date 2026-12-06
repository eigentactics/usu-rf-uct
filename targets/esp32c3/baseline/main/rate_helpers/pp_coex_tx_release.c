/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pp.h"

uint32_t pp_coex_tx_release(struct esf_buf *buf)
{
    uint32_t fc = buf->desc->buf[0];
    uint32_t type = fc & PP_FC0_TYPE_MASK;
    uint32_t event;

    if (type == PP_FC0_TYPE_MGMT) {
        uint32_t subtype = fc & PP_FC0_SUBTYPE_MASK;

        if (subtype == PP_FC0_SUBTYPE_BEACON)
            event = PP_COEX_EVENT_BEACON;
        else if (subtype == PP_FC0_SUBTYPE_DISASSOC ||
                 subtype == PP_FC0_SUBTYPE_DEAUTH)
            event = PP_COEX_EVENT_MGMT_DISCONNECT;
        else
            return (uint32_t)(uintptr_t)buf;
    } else if (type == PP_FC0_TYPE_DATA &&
               (fc & PP_FC0_DATA_NULL_MASK) == PP_FC0_DATA_NULL) {
        event = PP_COEX_EVENT_NULL_DATA;
    } else {
        return (uint32_t)(uintptr_t)buf;
    }

    return g_osi_funcs_p->_coex_wifi_release(event);
}
