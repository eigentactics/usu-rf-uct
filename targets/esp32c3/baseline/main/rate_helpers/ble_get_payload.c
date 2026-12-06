/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_le_v9_get_rxdone(uint32_t, uint32_t, uint32_t);
extern int phy_printf(const char *, ...);

uint32_t ble_get_payload(uint32_t descriptor, uint32_t payload, uint32_t output)
{
    const volatile uint32_t *desc =
        (const volatile uint32_t *)(uintptr_t)descriptor;
    uint32_t status = desc[0];
    uint32_t done = rw_le_v9_get_rxdone(descriptor, payload, output);

    if (done == 0 || (status & UINT32_C(0x00010000)) != 0)
        return done;

    uint32_t control = desc[1];
    uint32_t words = ((control >> 10) & UINT32_C(0x3f))
                   + ((control & UINT32_C(0x300)) != 0);

    const volatile uint32_t *src =
        (const volatile uint32_t *)(uintptr_t)payload;
    volatile uint32_t copy[words];

    for (uint32_t i = 0; i < words; ++i)
        copy[i] = src[i];

    phy_printf("\n");

    uint32_t first = copy[1] & UINT32_C(0xffff0000);
    uint32_t second = copy[2];
    volatile uint32_t *dst = (volatile uint32_t *)(uintptr_t)output;
    dst[0] = first;
    dst[1] = second;

    return (uint32_t)phy_printf("%x %x\n",
                                (unsigned int)first, (unsigned int)second);
}
