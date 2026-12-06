/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t btdm_ol_task_env[12];

uint32_t r_btdm_vnd_offload_process(uint32_t index, uint32_t arg)
{
    if (index > 1u)
        return arg;

    const uint8_t *slot = btdm_ol_task_env + 4u * index;
    const uint32_t address = (uint32_t)slot[0]
                           | ((uint32_t)slot[1] << 8)
                           | ((uint32_t)slot[2] << 16)
                           | ((uint32_t)slot[3] << 24);

    typedef uint32_t (*offload_handler_t)(uint32_t);
    return ((offload_handler_t)(uintptr_t)address)(arg);
}
