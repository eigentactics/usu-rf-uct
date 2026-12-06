/*
 * Reconstructed EFR32xG21 RAIL protocol timer wakeup reset.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define MMIO(address) (*(volatile uint32_t *)UINT32_C(address))
#define PROTIMER_FLAGS MMIO(0xb801c060)
#define PROTIMER_WAKE_THRESHOLD MMIO(0xb801c044)
#define PROTIMER_WAKE_CONFIG MMIO(0xb801c054)
#define RAC_STATUS MMIO(0xb802000c)

extern void PTI_AuxdataOutput(uint8_t value);
extern void RAC_RSM_IRQHandler(void);
extern uint32_t sli_rail_436bf61abb715dbe168d75ac0bccdfdf(void);
extern void sli_rail_2c0c7ba0065447faa0ab7205349f5d73(uint32_t, uint32_t, uint32_t);

void sli_rail_d5b550977201abcbb2803777a2b507a5(void)
{
    uint32_t flags = PROTIMER_FLAGS;
    PROTIMER_FLAGS = flags;
    uint32_t threshold = PROTIMER_WAKE_THRESHOLD;
    uint32_t busy = 0;
    if (threshold) {
        busy = RAC_STATUS >> 31;
        if (!busy) {
            uint32_t shift = PROTIMER_WAKE_CONFIG & 15u;
            busy = flags & ((1u << shift) - 1u);
        }
    }
    if (busy) {
        if (sli_rail_436bf61abb715dbe168d75ac0bccdfdf()) {
            MMIO(0xb801e064) = UINT32_C(0x20000010);
            MMIO(0xb801d070) = UINT32_C(0x20000010);
        }
    } else {
        PTI_AuxdataOutput(32);
        MMIO(0xb8021008) = 16;
        RAC_RSM_IRQHandler();
        MMIO(0xe000e284) = 32;
        if (sli_rail_436bf61abb715dbe168d75ac0bccdfdf()) {
            sli_rail_2c0c7ba0065447faa0ab7205349f5d73(0, 8, 0);
            MMIO(0xb801e064) = 16;
            MMIO(0xb801d070) = 16;
        }
        while ((RAC_STATUS & UINT32_C(0x0f000000)) <= UINT32_C(0x01000000)) {
        }
    }
    MMIO(0xb801c074) = UINT32_C(0x18011b01);
    MMIO(0xb801c078) = UINT32_C(0x1401);
}
