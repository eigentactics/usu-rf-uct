/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sdk_cfg_mask[];

uint32_t sdk_config_get_mask(void)
{
    uint32_t mask;
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r" (mask)
                      : "r" (sdk_cfg_mask)
                      : "memory");
    return mask;
}
