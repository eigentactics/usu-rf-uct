/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

int lmacReachShortLimit(uint8_t count)
{
    return count >= lmacConfMib.short_retry_limit;
}
