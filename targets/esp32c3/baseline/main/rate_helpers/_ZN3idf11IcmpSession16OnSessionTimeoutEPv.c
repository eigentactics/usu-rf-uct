/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t _ZN3idf11IcmpSession5CloseEv(void *);

uint32_t _ZN3idf11IcmpSession16OnSessionTimeoutEPv(void *self)
{
    return _ZN3idf11IcmpSession5CloseEv(self);
}
