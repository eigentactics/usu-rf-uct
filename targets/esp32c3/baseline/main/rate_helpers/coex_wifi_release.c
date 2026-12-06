/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

__attribute__((section(".coexiram.9")))
int coex_wifi_release(uint32_t event)
{
    return coex_core_release(COEX_REQUESTER_WIFI, event);
}
