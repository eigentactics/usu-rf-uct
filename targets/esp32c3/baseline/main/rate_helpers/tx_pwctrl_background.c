/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ram_tx_pwctrl_background(void);

uint32_t tx_pwctrl_background(void)
{
    return ram_tx_pwctrl_background();
}
