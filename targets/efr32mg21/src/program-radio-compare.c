/*
 * Reconstructed EFR32xG21 RAIL protocol timer compare programming.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define MMIO(address) (*(volatile uint32_t *)UINT32_C(address))
#define PROTIMER_COUNT MMIO(0xb801c020)
#define PROTIMER_IRQ_FLAGS MMIO(0xb801c064)
#define PROTIMER_IRQ_SET MMIO(0xb801d064)
#define PROTIMER_IRQ_CLEAR MMIO(0xb801e064)

extern const volatile unsigned char sli_rail_b1a34801bf30cc1514fb2857dcf77060[];
extern volatile uint8_t sli_rail_0d06f1ee4ad18ea63440e3dab85db2cd;
extern volatile uint8_t sli_rail_e557063ab17d1848a26f3a64413bbbf6[];
extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);
extern uint32_t CORE_EnterAtomic(void);
extern void CORE_ExitAtomic(uint32_t state);
extern uint32_t sli_rail_3d752c35229134eb0acd91db488d7c4c(uint64_t ticks);
extern uint64_t sli_rail_91df45e96a2874f76867d6f26ae534a0(uint32_t time);
extern void PTI_AuxdataOutput(uint8_t value);

uint32_t sli_rail_30b95b9e98ec0997b2a8f05421916f4a(uint32_t channel, uint32_t *target,
                                                 uint32_t mode, uint32_t actions)
{
    uint32_t critical = CORE_EnterCritical();
    if (mode == 2) {
        CORE_ExitCritical(critical);
        return 1;
    }

    uint32_t atomic = CORE_EnterAtomic();
    uint32_t start = PROTIMER_COUNT;
    uint32_t high = sli_rail_b1a34801bf30cc1514fb2857dcf77060[20];
    if (PROTIMER_IRQ_FLAGS & 4u) {
        start = PROTIMER_COUNT;
        ++high;
    }
    high &= 3u;
    CORE_ExitAtomic(atomic);
    uint32_t now = sli_rail_3d752c35229134eb0acd91db488d7c4c((uint64_t)high << 32 | start);
    uint32_t deadline = *target;
    if (mode == 1) {
        deadline += now + 1u;
        *target = deadline;
    }
    if (now - deadline < UINT32_C(0x40000000)) {
        CORE_ExitCritical(critical);
        return 0;
    }

    uint64_t ticks = sli_rail_91df45e96a2874f76867d6f26ae534a0(deadline);
    uint32_t compare = (uint32_t)ticks;
    uint32_t epochs = (uint32_t)(ticks >> 32) - high;
    if (start > compare) {
        --epochs;
        (void)MMIO(0xb801c038);
    }
    epochs &= 3u;
    sli_rail_e557063ab17d1848a26f3a64413bbbf6[channel] = epochs;

    if (epochs) {
        if (actions & 1u) {
            MMIO(0xb801e074) = UINT32_C(0x1f1f);
        }
        if (actions & 2u) {
            MMIO(0xb801e074) = UINT32_C(0x1f1f0000);
        }
        if (actions & 4u) {
            MMIO(0xb801c078) = 0;
        }
        if (actions & 8u) {
            MMIO(0xb801c058) = 0;
        }
    }

    volatile uint32_t *compare_channel = (volatile uint32_t *)(UINT32_C(0xb801c100) + 16u * channel);
    compare_channel[3] = compare;
    compare_channel[0] = 17;
    uint32_t counter = PROTIMER_COUNT;
    uint32_t pending = PROTIMER_IRQ_FLAGS;
    uint8_t mask = 1u << channel;
    uint32_t interrupt = UINT32_C(256) << channel;
    uint8_t active = sli_rail_0d06f1ee4ad18ea63440e3dab85db2cd | mask;
    sli_rail_0d06f1ee4ad18ea63440e3dab85db2cd = active;
    if (counter - start < compare - start || (pending & interrupt)) {
        CORE_ExitCritical(critical);
        return 1;
    }

    if (sli_rail_e557063ab17d1848a26f3a64413bbbf6[channel]) {
        PROTIMER_IRQ_SET = interrupt;
        CORE_ExitCritical(critical);
        return 1;
    }
    if (mode == 0) {
        *(volatile uint32_t *)(UINT32_C(0xb801e100) + 16u * channel) = 1;
        PROTIMER_IRQ_CLEAR = interrupt;
        uint32_t nested = CORE_EnterCritical();
        sli_rail_0d06f1ee4ad18ea63440e3dab85db2cd &= (uint8_t)~mask;
        CORE_ExitCritical(nested);
        CORE_ExitCritical(critical);
        return 0;
    }

    PROTIMER_IRQ_SET = interrupt;
    if (actions & 1u) {
        MMIO(0xb801e074) = UINT32_C(0x1f1f);
        MMIO(0xb801d074) = UINT32_C(0x101);
        MMIO(0xb801e074) = UINT32_C(0x1f1f);
    }
    if (actions & 2u) {
        MMIO(0xb801e074) = UINT32_C(0x1f1f0000);
        MMIO(0xb801d074) = UINT32_C(0x01010000);
        MMIO(0xb801e074) = UINT32_C(0x1f1f0000);
    }
    if (actions & 4u) {
        MMIO(0xb8020010) = 1;
    }
    if (actions & 8u) {
        PTI_AuxdataOutput(0x21);
        MMIO(0xb801c00c) = UINT32_C(0x10000);
    }
    CORE_ExitCritical(critical);
    return 1;
}
