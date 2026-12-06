/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_is_6m;

int esp_mesh_set_6m_rate(uint8_t rate)
{
    s_is_6m = rate;
    return 0;
}
