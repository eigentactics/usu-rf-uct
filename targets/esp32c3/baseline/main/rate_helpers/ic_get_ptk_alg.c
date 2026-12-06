/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/if_hwctrl.h"

uint8_t ic_get_ptk_alg(uint32_t index)
{
    return if_ctrl[index].ptk_alg;
}
