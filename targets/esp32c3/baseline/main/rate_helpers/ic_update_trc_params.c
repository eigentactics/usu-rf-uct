/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *rc_get_trc_by_index(uint32_t, uint32_t);
extern uint32_t rcUpdateAMPDUParam(uint32_t, uint32_t, uint32_t, uint32_t);

void ic_update_trc_params(uint32_t ifx, uint32_t index,
                          uint8_t param, uint8_t flags)
{
    uint8_t *trc = rc_get_trc_by_index(ifx, index);

    if (trc == 0)
        return;

    trc[130] = param;
    (void)rcUpdateAMPDUParam((uint32_t)(uintptr_t)trc, param,
                             flags & 3u, (flags >> 2) & 7u);
}
