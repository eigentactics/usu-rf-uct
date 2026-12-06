/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *sdk_cfg_priv_opts;

uint32_t sdk_config_priv_update_prog_delay(uint32_t delay)
{
    /* The offset is relative to the symbol, not to the pointer it holds. */
    uintptr_t addr = (uintptr_t)&sdk_cfg_priv_opts + 0x2cu;
    *(volatile uint8_t *)addr = (uint8_t)delay;
    return delay;
}
