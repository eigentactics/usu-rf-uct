/*
 * Reconstructed EFR32xG21 RAIL radio preparation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define DEVICE_FLAGS (*(const volatile uint32_t *)UINT32_C(0x0fe0814c))
#define RAC_FLAGS_SET (*(volatile uint32_t *)UINT32_C(0xb802107c))
#define RADIO_CONTROL (*(volatile uint32_t *)UINT32_C(0xb800402c))
#define RAC_CONTROL_SET (*(volatile uint32_t *)UINT32_C(0xb8021014))

extern const volatile uint8_t sli_rail_125ec31d46a455a6cd0914d6eaef7418;
extern void *volatile RAIL_ActiveHandle;
extern void sli_rail_99f0e717b1ae5f07aeace88464176fa9(uint32_t mode, uint32_t notify);

void sli_rail_3e587e95c937431090ed1e304e004f0f(void)
{
    uint32_t flags = DEVICE_FLAGS;
    if (flags == UINT32_MAX || (flags & (UINT32_C(1) << 30))) {
        return;
    }
    uint8_t revision = sli_rail_125ec31d46a455a6cd0914d6eaef7418;
    if (revision <= 1 || revision == 8) {
        return;
    }
    if (RAIL_ActiveHandle) {
        sli_rail_99f0e717b1ae5f07aeace88464176fa9(3, 0);
    }
    RAC_FLAGS_SET = UINT32_C(1) << 26;
    RADIO_CONTROL = UINT32_C(1) << 9;
    RAC_CONTROL_SET = 1;
}
