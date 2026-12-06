/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *rc_get_trc_by_index(uint32_t, uint32_t);
extern uint32_t trc_onAmpduOp(uint32_t, uint32_t, uint32_t);

int ic_ampdu_op(uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    uint8_t *trc = rc_get_trc_by_index(arg0, arg1);
    return (int)trc_onAmpduOp((uint32_t)(uintptr_t)trc,
                             arg3 == 1u ? 2u : 1u, arg2);
}
