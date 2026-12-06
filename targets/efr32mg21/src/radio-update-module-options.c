/*
 * Reconstructed EFR32xG21 RAIL checked module option update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern volatile uint8_t sli_rail_125ec31d46a455a6cd0914d6eaef7418;
extern void sli_rail_e19e9dbc170fb3b61b61cf232a51ebdc(uint32_t checked, uint32_t mask);

void sli_rail_31e8e9e648a01e5cc4f5a8f5bfb13431(uint32_t checked, uint32_t mask)
{
    uint8_t options = sli_rail_125ec31d46a455a6cd0914d6eaef7418;
    if (options == 16 || !checked) {
        sli_rail_e19e9dbc170fb3b61b61cf232a51ebdc(checked, mask);
        return;
    }
    sli_rail_125ec31d46a455a6cd0914d6eaef7418 = (uint8_t)(options & ~mask);
}
