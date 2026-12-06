/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t comp_0;
extern uint32_t comp_128;

int bt_mesh_comp128_equals_0(void)
{
    return comp_0 == comp_128;
}
