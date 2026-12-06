/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ap_no_lr;

void wl_clear_ap_no_lr(void)
{
    ap_no_lr = 0;
}
