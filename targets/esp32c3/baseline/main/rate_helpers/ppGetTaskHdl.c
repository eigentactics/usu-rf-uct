/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *pp_task_hdl;

uint32_t ppGetTaskHdl(void)
{
    return (uint32_t)(uintptr_t)pp_task_hdl;
}
