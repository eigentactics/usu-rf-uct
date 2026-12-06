/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/if_hwctrl.h"

extern int wDev_Insert_KeyEntry(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t);

int ic_set_key(uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3,
               uint32_t arg4, uint32_t arg5, uint32_t arg6, uint32_t arg7,
               uint8_t arg8)
{
    struct ic_if_ctrl *ctrl = &if_ctrl[arg0];

    if (arg4 > 3u) {
        ctrl->ptk_alg = (uint8_t)arg1;
    } else if (arg1 == 0u) {
        IC_IF_KEY_ALGS(ctrl) = 0;
    } else {
        ctrl->gtk_alg = (uint8_t)arg1;
    }

    return wDev_Insert_KeyEntry(arg1, arg0, arg2, arg3, arg4, arg5, arg6,
                               arg7, (uint32_t)arg8);
}
