/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ftm.h"
#include "net80211/nvs.h"

/*
 * Start time of the session's next burst: the next beacon-interval boundary
 * after timestamp, plus 6 ms, plus one step for each burst slot below the
 * session's own.
 */
uint64_t ftm_resp_get_burst_inst_delay(const struct ftm_resp_session *resp,
                                       uint64_t timestamp)
{
    uint32_t period = (uint32_t)g_wifi_nvs->bcn_interval << 10;
    uint32_t step = ((period - UINT32_C(6000)) / UINT32_C(3000))
                    * UINT32_C(1000);
    uint64_t delay = timestamp + UINT64_C(6000) + period
                    - timestamp % (uint64_t)period;

    uint8_t slot = resp->burst_slot;
    for (unsigned bit = 0; bit < 3; ++bit) {
        if ((slot >> bit) & 1u)
            break;
        delay += step;
    }

    return delay;
}
