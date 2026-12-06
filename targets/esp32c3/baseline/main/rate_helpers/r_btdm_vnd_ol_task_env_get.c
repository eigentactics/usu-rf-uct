/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern uint8_t btdm_ol_task_env[12];

__attribute__((section(C3_BTDM_SECTION(".iram1.1", ".text.r_btdm_vnd_ol_task_env_get"))))
uint32_t r_btdm_vnd_ol_task_env_get(void)
{
    return (uint32_t)(uintptr_t)&btdm_ol_task_env[0];
}
