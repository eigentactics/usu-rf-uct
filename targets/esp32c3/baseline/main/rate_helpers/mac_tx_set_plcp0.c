/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/hal_mac.h"

int mac_tx_set_plcp0(void *arg)
{
    const uint8_t *input = arg;
    const uint8_t *desc;
    const uint8_t *control;
    uint32_t plcp;
    uint32_t flags;
    int16_t field20;

    memcpy(&desc, input, sizeof desc);
    memcpy(&plcp, desc + 4, sizeof plcp);
    memcpy(&control, desc + 44, sizeof control);
    plcp = (plcp & UINT32_C(0x000fffff)) | UINT32_C(0x00200000);
    memcpy(&field20, input + 20, sizeof field20);
    memcpy(&flags, control, sizeof flags);

    if (field20 <= 0 && (flags & UINT32_C(0xc0)) != UINT32_C(0x80) &&
        (uint8_t)(control[12] - 16) > 15) {
        plcp |= UINT32_C(0x00400000);
    }

    if ((flags & UINT32_C(0x402)) == 0 &&
        (flags & UINT32_C(0x00480000)) != UINT32_C(0x00400000)) {
        uint32_t format;

        if (flags & UINT32_C(0x00100000))
            format = 3;
        else if (flags & UINT32_C(0x00080000))
            format = 2;
        else
            format = 1;

        plcp = (plcp & UINT32_C(0xf8ffffff)) | (format << 24);
    }

    plcp = (plcp & UINT32_C(0xe7ffffff)) |
           (((flags >> 5) & UINT32_C(0x18)) << 24);

    uintptr_t address = WIFI_MAC_TXQ_PLCP0_REG((uintptr_t)input[4]);
    *(volatile uint32_t *)address = plcp;
    return 0;
}
