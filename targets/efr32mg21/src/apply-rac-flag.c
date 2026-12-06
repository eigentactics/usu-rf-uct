/*
 * Reconstructed EFR32xG21 RAIL cached RAC flag update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define CONTROL_REGISTER (*(volatile uint32_t *)UINT32_C(0xb0001ea8))
#define RAC_SR0_SET (*(volatile uint32_t *)UINT32_C(0xb8021070))
#define RAC_SR0_CLEAR (*(volatile uint32_t *)UINT32_C(0xb8022070))

extern void sli_rail_fc431c63280fcec9c8f1f2616df249e6(void *handle, uint32_t mask, uint32_t value);

void sli_rail_a06f36e75bf41143ad151f38401105ae(void *handle)
{
    const volatile unsigned char *flags = (const unsigned char *)handle + 36;
    uint32_t control;
    __builtin_memcpy(&control, (const unsigned char *)handle + 280, sizeof(control));
    CONTROL_REGISTER = control;
    sli_rail_fc431c63280fcec9c8f1f2616df249e6(handle, 0x800, (*flags & 0x10u) << 7);
    if (*flags & 0x10u) {
        RAC_SR0_SET = 0x200;
    } else {
        RAC_SR0_CLEAR = 0x200;
    }
}
