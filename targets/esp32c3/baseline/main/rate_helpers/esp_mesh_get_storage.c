/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];

uint8_t esp_mesh_get_storage(void)
{
    return g_ic[0x215];
}
