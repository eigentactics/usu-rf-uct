/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/if_hwctrl.h"

extern uint32_t wDev_Crypto_Disable(uint32_t, uint32_t);

void ic_disable_crypto(uint32_t index, uint32_t flag)
{
    if (flag != 0)
        return;

    IC_IF_KEY_ALGS(&if_ctrl[index]) = 0;
    (void)wDev_Crypto_Disable(index, flag);
}
