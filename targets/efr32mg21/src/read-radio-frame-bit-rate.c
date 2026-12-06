/*
 * Reconstructed EFR32xG21 RAIL frame-specific radio bit rate.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct radio_frame_rate {
    uint8_t reserved[17];
    uint8_t phy;
    uint8_t reserved_after_phy[2];
    uint16_t channel;
};

typedef uint32_t radio_rate_word_t __attribute__((may_alias));

extern uint32_t sli_rail_32fca4e0317a75a73f64b707fd6986c3(const volatile uint8_t *radio,
                                                        const volatile struct radio_frame_rate *frame);

uint32_t sli_rail_83a3874c81bc5511d0e4d7f8af307385(const volatile uint8_t *radio,
                                                     const volatile struct radio_frame_rate *frame)
{
    const uint8_t mode = radio[39];
    if (mode == 5 || mode == 6 || mode == 8) {
        const uint8_t phy = frame->phy;
        if (phy == 0) {
            return 500000;
        }
        if (phy == 1) {
            return 125000;
        }
        if (phy == 2) {
            return 1000000;
        }
    }

    const volatile radio_rate_word_t *flags = (const volatile radio_rate_word_t *)(radio + 344);
    const volatile radio_rate_word_t *options = (const volatile radio_rate_word_t *)(radio + 152);
    if ((*flags & 0x80u) && (*options & 0xfdu) == 13u && frame->channel > 26u) {
        return 2000000;
    }
    return sli_rail_32fca4e0317a75a73f64b707fd6986c3(radio, frame);
}
