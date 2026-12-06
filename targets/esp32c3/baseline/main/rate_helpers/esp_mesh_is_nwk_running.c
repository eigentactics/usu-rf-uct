/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_nwk_task;

uint32_t esp_mesh_is_nwk_running(uint32_t task)
{
    return (uintptr_t)mesh_nwk_task == task;
}
