/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t sdk_cfg_opts[];

uint32_t r_sdk_config_set_opts(uint32_t opts)
{
    return (uint32_t)(uintptr_t)memcpy(sdk_cfg_opts,
                                      (const void *)(uintptr_t)opts,
                                      36);
}
