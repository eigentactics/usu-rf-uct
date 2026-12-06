/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/lmac.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void lmacStopTransmit(uint8_t);

int lmac_stop_hw_txq(void)
{
    wifi_log(6u, 1u, 3u, "lmac stop hw txq");

    for (unsigned ac = 0; ac < LMAC_AC_NUM; ++ac) {
        uint8_t state = our_instances_ptr[sizeof(struct lmac_ac) * ac +
                                          offsetof(struct lmac_ac, state)];

        if (state != 0u) {
            wifi_log(6u, 64u, 2u, "sw txq[%d] state(%d) is not idle", ac, state);
            lmacStopTransmit((uint8_t)ac);
        }
    }

    return 0;
}
