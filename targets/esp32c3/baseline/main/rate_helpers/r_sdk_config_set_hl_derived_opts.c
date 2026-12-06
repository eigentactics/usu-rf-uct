/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sdk_cfg_hl_d_opts[];

uint32_t r_sdk_config_set_hl_derived_opts(uint32_t arg)
{
    const volatile uint8_t *src = (const volatile uint8_t *)(uintptr_t)arg;
    volatile uint8_t *dst = sdk_cfg_hl_d_opts;

    dst[0] = src[0];
    dst[1] = src[1];
    return arg;
}
