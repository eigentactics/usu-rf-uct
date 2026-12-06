/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t is_nwk_running;

uint32_t esp_mesh_is_nwk_inited(void)
{
    return is_nwk_running;
}
