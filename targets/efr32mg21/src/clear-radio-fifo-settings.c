/*
 * Reconstructed EFR32xG21 RAIL radio FIFO settings reset.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#include <stddef.h>

extern void *radio_fifo_memset(void *, int, size_t) __asm__("memset");

uint32_t sli_rail_c95e9d4ad5fb39bdcaabe1c820867429(void)
{
    radio_fifo_memset((void *)UINT32_C(0xb0001edc), 0, 72);
    return 0;
}
