/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sdk_cfg_priv_opts_extend[2];

uint32_t r_sdk_cfg_priv_opts_ext_get(void)
{
    return (uint32_t)(uintptr_t)sdk_cfg_priv_opts_extend;
}
