/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t bt_mesh_raw_uar_size_le(const uint8_t *uar)
{
    return 2u + (*uar & 1u);
}
