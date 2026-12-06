/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pp_register_config_cb(uint32_t);

uint8_t ic_register_config_cb(void *config)
{
    if (!config)
        return 0;

    (void)pp_register_config_cb((uint32_t)(uintptr_t)config);
    return 1;
}
