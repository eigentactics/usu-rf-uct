/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

void wapi_sm_set_own_addr(uint8_t *sm, uint8_t *addr)
{
    memcpy(sm + 204, addr, 6);
}
