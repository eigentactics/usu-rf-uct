/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ap_no_lr;

uint8_t wl_is_ap_no_lr(void)
{
    return ap_no_lr;
}
