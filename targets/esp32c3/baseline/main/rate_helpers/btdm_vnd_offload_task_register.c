/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t btdm_ol_task_env[12];

uint32_t btdm_vnd_offload_task_register(uint32_t index, uint32_t callback)
{
    if (index > 1u || callback == 0u)
        return UINT32_MAX;

    memcpy(btdm_ol_task_env + 4u * index, &callback, sizeof callback);
    return 0u;
}
