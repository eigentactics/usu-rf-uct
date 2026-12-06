/*
 * Reconstructed EFR32xG21 RAIL radio settings for the detected chip revision.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

struct chip_revision {
    uint8_t minor;
    uint8_t major;
    uint16_t part_number;
};

extern void SYSTEM_ChipRevisionGet(struct chip_revision *revision);
extern void sli_rail_f53ff135c009d31a1baa0dc94b6c28f0(void);
extern volatile uint32_t sli_rail_8e5f92557b02add76aa494081820c844;

void sli_rail_2d55024751d647dfef36f5f548d0f2cb(void)
{
    struct chip_revision revision;
    SYSTEM_ChipRevisionGet(&revision);
    REG32(0xb8018054) = 0x48;
    REG32(0xb80200d4) &= ~0x1f800u;
    (void)REG32(0xb0002000);
    uint8_t trim = 6;
    if (revision.major == 2 || revision.major == 3) {
        REG32(0xb80213fc) = 0x40;
        uint8_t stored_trim = (uint8_t)REG32(0x0fe0825c);
        if (stored_trim != 0xff) {
            trim = stored_trim;
        }
    } else {
        sli_rail_f53ff135c009d31a1baa0dc94b6c28f0();
    }
    REG32(0xb80203fc) |= (uint16_t)((uint32_t)trim << 12);
    sli_rail_8e5f92557b02add76aa494081820c844 = REG32(0xb8020130);
}
