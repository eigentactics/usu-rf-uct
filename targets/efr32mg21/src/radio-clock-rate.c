/*
 * Reconstructed EFR32xG21 RAIL configured radio clock rate.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef uint32_t field_t __attribute__((may_alias));
extern const unsigned char *volatile RAIL_ActiveHandle;
extern uint32_t sli_rail_85395b01c0ad26d73deed4fa79fbb56f(void);

uint32_t sli_rail_5f12b34062831b04c973e29e5af1c3e1(void)
{
    const unsigned char *handle = RAIL_ActiveHandle;
    uintptr_t phy = *(const volatile field_t *)(handle + 228);
    if (phy && *(const volatile field_t *)phy > 10u) {
        return *(const volatile field_t *)(phy + 64u);
    }
    return sli_rail_85395b01c0ad26d73deed4fa79fbb56f();
}
