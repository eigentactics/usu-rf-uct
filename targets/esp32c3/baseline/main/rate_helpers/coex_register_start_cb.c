/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_register_start_cb(int (*cb)(void))
{
    return coex_core_register_start_cb(cb);
}
