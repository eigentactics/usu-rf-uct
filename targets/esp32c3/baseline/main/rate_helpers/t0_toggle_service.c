/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t __toggle_service(uint32_t timer);

uint32_t t0_toggle_service(void)
{
    return __toggle_service(0);
}
