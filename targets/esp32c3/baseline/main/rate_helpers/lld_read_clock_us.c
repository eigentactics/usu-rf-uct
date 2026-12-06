/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

typedef struct {
    uint32_t hs;
    uint32_t hus;
} rwip_time_us_t;

extern rwip_time_us_t rwip_time_get_us(void);

__attribute__((section(C3_BTDM_SECTION(".iram1.6", ".text.lld_read_clock_us"))))
uint32_t lld_read_clock_us(void)
{
    const rwip_time_us_t time = rwip_time_get_us();
    const uint64_t half_us = (uint64_t)time.hs * 625u + time.hus;

    return (uint32_t)(half_us >> 1);
}
