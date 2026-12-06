/*
 * Reconstructed EFR32xG21 RAIL PTI protocol validation and register update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern uint8_t sli_rail_a4b57b9485a34098ab089f4c182a3c25(void *handle);
extern void sli_rail_ed4c2a7747fdb9a9b929d9376369347c(void *handle);

uint32_t sli_rail_4775d80a8fe4d9976ce86a6ec19b0158(void *handle, uint32_t protocol)
{
    if (protocol > 15u) {
        return 33;
    }
    if (sli_rail_a4b57b9485a34098ab089f4c182a3c25(handle) != 1u) {
        return 2;
    }
    REG32(0xb0001f3cu) = (REG32(0xb0001f3cu) & ~UINT32_C(15)) | protocol;
    sli_rail_ed4c2a7747fdb9a9b929d9376369347c(handle);
    return 0;
}
