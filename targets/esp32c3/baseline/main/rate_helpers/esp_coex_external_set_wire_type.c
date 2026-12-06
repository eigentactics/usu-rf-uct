/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* external_coex_wire_t (esp_coexist.h) */
void esp_coex_external_set_wire_type(uint32_t wire_type)
{
    g_external_coex_wire_type = wire_type;
}
