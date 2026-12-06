/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pp.h"

extern uint8_t current_ifidx_0;
extern uint32_t pm_allow_tx(uint8_t ifidx);
extern uint32_t ppMapWaitTxq(uint8_t ifidx);

uint32_t ppProcessWaitingQueue(void)
{
    volatile uint8_t *const current = &current_ifidx_0;
    uint8_t ifidx = *current;
    int last_mapped = -1;
    uint32_t result;

    do {
        result = pm_allow_tx(ifidx);
        if (result != 0) {
            result = ppMapWaitTxq(ifidx);
            if (result != 0)
                last_mapped = ifidx;
        }

        ifidx = (uint8_t)(ifidx + 1);
        if (ifidx == PP_IFX_NUM)
            ifidx = 0;
    } while (*current != ifidx);

    if (last_mapped != -1) {
        uint8_t next = (uint8_t)(last_mapped + 1);
        *current = next == PP_IFX_NUM ? 0 : next;
    }

    return result;
}
