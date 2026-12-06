/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_bt_release(uint32_t event)
{
    return coex_core_release(COEX_REQUESTER_BT, event);
}
