/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/beacon_offset.h"

uint8_t pm_beacon_offset_is_enabled(void)
{
    return s_pm_beacon_offset_config.sample_period != 0;
}
