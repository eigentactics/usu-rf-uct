/*
 * Reconstructed EFR32xG21 RAIL protocol timer wakeup configuration.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define PROTIMER_CONTROL (*(volatile uint32_t *)UINT32_C(0xb801c008))
#define PROTIMER_WAKE_DELAY (*(volatile uint32_t *)UINT32_C(0xb801c040))
#define PROTIMER_WAKE_THRESHOLD (*(volatile uint32_t *)UINT32_C(0xb801c044))
#define PROTIMER_WAKE_CONFIG (*(volatile uint32_t *)UINT32_C(0xb801c054))
#define CLOCK_WAKE_FLAGS (*(const volatile uint32_t *)UINT32_C(0xb800c088))

typedef uint32_t word_field_t __attribute__((may_alias));

extern void sli_rail_205167ae842e22724c3f35c6430eeddb(uint32_t, uint32_t, uint32_t);
extern uint32_t sli_rail_5f12b34062831b04c973e29e5af1c3e1(void);
extern uint64_t sli_rail_91df45e96a2874f76867d6f26ae534a0(uint32_t time);

void sli_rail_c56d74b2e97779a8ba6abf73cb41be06(const void *handle, uint32_t delay, uint32_t channel,
                                               uint32_t flags, uint8_t enabled, uint8_t source,
                                               uint8_t divisor)
{
    PROTIMER_CONTROL = (PROTIMER_CONTROL & ~UINT32_C(0xf00000)) | UINT32_C(0x500000);
    PROTIMER_WAKE_CONFIG = ((uint32_t)source << 24) | ((uint32_t)enabled << 16)
                          | ((uint32_t)divisor << 8) | (flags << 4) | (enabled ? channel : 0);
    sli_rail_205167ae842e22724c3f35c6430eeddb(delay < 65536, 24, 745);
    PROTIMER_WAKE_DELAY = delay;
    if (enabled) {
        uint32_t lead = *(const volatile word_field_t *)((const unsigned char *)handle + 8);
        uint32_t clock = CLOCK_WAKE_FLAGS;
        if (lead < 90) {
            lead = 90;
        }
        if (clock & (1u << 6)) {
            uint32_t rate = sli_rail_5f12b34062831b04c973e29e5af1c3e1();
            if (rate) {
                lead += 4000000u / rate;
            }
        }
        uint32_t threshold = (uint32_t)sli_rail_91df45e96a2874f76867d6f26ae534a0(lead) + 1u;
        PROTIMER_WAKE_THRESHOLD = delay < threshold ? 0 : threshold;
    }
}
