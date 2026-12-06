/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/if_hwctrl.h"

void ic_del_ptk_and_gtk_alg(uint32_t index)
{
    IC_IF_KEY_ALGS(&if_ctrl[index]) = 0;
}
