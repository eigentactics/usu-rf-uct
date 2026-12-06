/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

int lmacReachLongLimit(uint8_t retry_count)
{
    return retry_count >= lmacConfMib.long_retry_limit;
}
