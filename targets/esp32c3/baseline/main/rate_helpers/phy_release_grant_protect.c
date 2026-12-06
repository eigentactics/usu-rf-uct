/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int phy_release_grant_protect(void)
{
    return coex_core_release(COEX_REQUESTER_PHY, COEX_EVENT_PHY_GRANT_PROTECT);
}
