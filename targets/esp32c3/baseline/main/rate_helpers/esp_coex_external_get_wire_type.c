/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* external_coex_wire_t (esp_coexist.h) */
uint32_t esp_coex_external_get_wire_type(void)
{
    return g_external_coex_wire_type;
}
