/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint64_t hal_get_tsf_time(uint32_t);

uint64_t esp_mesh_get_tsf_time(void)
{
    return hal_get_tsf_time(0u);
}
