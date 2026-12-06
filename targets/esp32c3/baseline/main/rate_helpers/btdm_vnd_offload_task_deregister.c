/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t btdm_ol_task_env[12];

typedef uint32_t alias_word_t __attribute__((__may_alias__));

uint32_t btdm_vnd_offload_task_deregister(uint32_t task)
{
    if (task > 1u)
        return UINT32_MAX;

    *(volatile alias_word_t *)(btdm_ol_task_env + 4u * task) = 0;
    return 0;
}
