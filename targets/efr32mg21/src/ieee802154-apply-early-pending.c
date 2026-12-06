/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 early frame pending option.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern void sli_rail_fc431c63280fcec9c8f1f2616df249e6(void *handle, uint32_t mask, uint32_t options);

uint32_t sli_rail_8e616e8a6f516b4e161bcfdd2d0c1453(void *handle, uint8_t enable)
{
    sli_rail_fc431c63280fcec9c8f1f2616df249e6(handle, UINT32_C(1) << 20, (uint32_t)enable << 20);
    return 0;
}
