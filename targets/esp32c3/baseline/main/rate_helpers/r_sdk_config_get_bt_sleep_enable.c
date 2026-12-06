/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rw_sleep_enable[];

uint32_t r_sdk_config_get_bt_sleep_enable(void)
{
    return rw_sleep_enable[0];
}
