/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sdk_cfg_opts_ext[];

uint32_t r_sdk_config_get_opts_ext(void)
{
    return (uint32_t)(uintptr_t)sdk_cfg_opts_ext;
}
