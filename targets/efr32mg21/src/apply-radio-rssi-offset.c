/*
 * Reconstructed EFR32xG21 RAIL radio RSSI offset programming.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define RADIO_RSSI_CONTROL (*(volatile uint32_t *)UINT32_C(0xb800c01c))

extern void *volatile RAIL_ActiveHandle;
extern volatile int8_t sli_rail_08d1a986c4d60bf6ed7ab6ba0f7c8b79;
extern uint8_t sli_rail_a4b57b9485a34098ab089f4c182a3c25(void *);
extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t saved);

uint32_t sli_rail_d02596bebc40577addedcb0f3fcccabb(uintptr_t handle, int8_t offset)
{
    if (!handle) {
        if (RAIL_ActiveHandle) {
            return 14;
        }
        if (offset < -35 || offset > 35) {
            return 33;
        }
        sli_rail_08d1a986c4d60bf6ed7ab6ba0f7c8b79 = offset;
        return 0;
    }
    if (sli_rail_a4b57b9485a34098ab089f4c182a3c25((void *)handle) != 1) {
        return 2;
    }
    const int32_t total = sli_rail_08d1a986c4d60bf6ed7ab6ba0f7c8b79 + offset;
    if (total < -35 || total > 35) {
        return 33;
    }
    ((volatile int8_t *)handle)[40] = offset;
    const uint32_t saved = CORE_EnterCritical();
    const uint32_t field = (uint32_t)(28 - total) << 11;
    RADIO_RSSI_CONTROL = (RADIO_RSSI_CONTROL & ~UINT32_C(0x7f800)) | (field & UINT32_C(0x7f800));
    CORE_ExitCritical(saved);
    return 0;
}
