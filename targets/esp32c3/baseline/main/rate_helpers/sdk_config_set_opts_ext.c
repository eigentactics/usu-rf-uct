/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t sdk_cfg_opts_ext[40];

uint32_t sdk_config_set_opts_ext(uint32_t opts)
{
    return (uint32_t)(uintptr_t)memcpy(sdk_cfg_opts_ext,
                                      (const void *)(uintptr_t)opts,
                                      sizeof sdk_cfg_opts_ext);
}
