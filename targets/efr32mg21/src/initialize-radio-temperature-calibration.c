/*
 * Reconstructed EFR32xG21 RAIL radio temperature calibration defaults.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define RAW16(address) (*(volatile uint16_t *)(uintptr_t)(address))
#define RAW8(address) (*(volatile uint8_t *)(uintptr_t)(address))

void sli_rail_2079853137a39b9d404b4228d973f1ee(void)
{
    RAW16(0xb0001f4au) = 5;
    RAW8(0xb0001f49u) = (RAW8(0xb0001f49u) & 1u) | 0x8cu;
}
