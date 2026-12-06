/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t bt_mesh_uar_len_present(const volatile uint16_t *uar)
{
    return (uint32_t)(*uar & 1u);
}
