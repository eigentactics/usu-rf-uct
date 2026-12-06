/*
 * Reconstructed EFR32xG21 RAIL radio timing register update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct radio_timing_input {
    uint32_t microseconds[7];
    uint16_t short_delay;
};

typedef uint32_t radio_word_t __attribute__((may_alias));

extern volatile uint32_t sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[4];
extern volatile uint32_t sli_rail_9c2a5a1193e307c22559a2580488663c;
extern const volatile uint8_t *volatile RAIL_ActiveHandle;
extern void (*volatile sli_rail_1735c4d38e84f6ce03a9829499886986)(
    uint32_t, volatile uint32_t *, volatile uint32_t *);
extern void sli_rail_f39a1761ed365f497139ce798b981b67(const void *);
extern uint32_t sli_rail_06b1ea13261364007801a74aa7e1e357(int32_t);
extern uint32_t sli_rail_43ae21a22b6204273e89e527a423910e(uint32_t);
extern uint32_t sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(const volatile uint8_t *);

void sli_rail_970d9248a37232567f89ad6c94dd6fe8(const volatile struct radio_timing_input *delay,
                                               uint32_t profile, volatile uint32_t *registers, uint32_t mask)
{
    sli_rail_f39a1761ed365f497139ce798b981b67((const void *)(uintptr_t)profile);
    if (!delay) {
        return;
    }

    if (mask & 4u) {
        uint32_t delay_us = delay->microseconds[4];
        uint32_t scaled = delay_us ? 1000u * delay_us - 3500u - sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[2] : 60000u;
        registers[7] = sli_rail_06b1ea13261364007801a74aa7e1e357((int32_t)scaled);
        delay_us = delay->short_delay;
        scaled = delay_us ? 1000u * delay_us - 3500u - sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[2] : 60000u;
        registers[4] = sli_rail_06b1ea13261364007801a74aa7e1e357((int32_t)scaled);
        delay_us = delay->microseconds[3];
        const volatile uint8_t *handle = RAIL_ActiveHandle;
        scaled = 60000;
        if (delay_us) {
            const uint32_t first = sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[2];
            const uint32_t second = sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[1];
            scaled = 1000u * delay_us - 3500u - first - second;
        }
        const uint64_t factor = sli_rail_9c2a5a1193e307c22559a2580488663c;
        const uint64_t product = factor * (uint64_t)(int64_t)(int32_t)scaled;
        registers[5] = (uint32_t)((product + 0x01000000u) >> 25) - 128u;
        registers[6] = *(const volatile uint32_t *)UINT32_C(0xb0001f6c);
        if (sli_rail_1735c4d38e84f6ce03a9829499886986 && sli_rail_5cc919fc20dd52f2d4dcd0fd622a0329(handle)) {
            void (*const callback)(uint32_t, volatile uint32_t *, volatile uint32_t *) =
                sli_rail_1735c4d38e84f6ce03a9829499886986;
            const uint32_t selector = *(const volatile radio_word_t *)(handle + 216);
            callback(selector, sli_rail_f9bca167b18e7011edfdb6d3ce9531c6, registers);
        }
        registers[10] = sli_rail_43ae21a22b6204273e89e527a423910e(delay->microseconds[6]);
    }

    if (mask & 2u) {
        uint32_t delay_us = delay->microseconds[1];
        uint32_t scaled = delay_us ? 1000u * delay_us + sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[0] + 10000u : 0u;
        registers[9] = sli_rail_06b1ea13261364007801a74aa7e1e357((int32_t)scaled);
        delay_us = delay->microseconds[5];
        scaled = delay_us ? 1000u * delay_us + sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[3] - 8400u : 30000u;
        registers[8] = sli_rail_06b1ea13261364007801a74aa7e1e357((int32_t)scaled);
    }

    if (mask & 4u) {
        uint32_t delay_us = delay->microseconds[2];
        uint32_t scaled = delay_us ? 1000u * delay_us - 8400u : 30000u;
        registers[2] = sli_rail_06b1ea13261364007801a74aa7e1e357((int32_t)scaled);
        delay_us = delay->microseconds[0];
        scaled = delay_us ? 1000u * delay_us + sli_rail_f9bca167b18e7011edfdb6d3ce9531c6[0] + 10000u : 0u;
        registers[3] = sli_rail_06b1ea13261364007801a74aa7e1e357((int32_t)scaled);
    }
}
