/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint8_t init_param_default[128];
extern void spi_flash_attach(uint32_t config, bool legacy);
extern int spi_flash_read(uint32_t address, uint32_t *dest, int32_t length);
extern int phy_printf(const char *format, ...);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t init_param_read(void)
{
    uint32_t flash_words[32];
    const unsigned char *flash = (const unsigned char *)flash_words;
    unsigned int matches = 0;

    spi_flash_attach(0, false);
    (void)spi_flash_read(UINT32_C(0x60000), flash_words, 128);

    for (unsigned int i = 0; i < 16; ++i)
        matches += (flash[i] == 0x5a);

    if (matches != 16)
        return 0;

    phy_printf("use flash init parameters\n");
    *(alias_u32 *)(init_param_default + 44) = flash_words[4];
    *(alias_u16 *)(init_param_default + 48) =
        (uint16_t)(flash_words[5] & UINT32_C(0xffff));

    for (unsigned int i = 0; i < 20; ++i)
        init_param_default[61 + i] = flash[22 + i];

    init_param_default[105] = flash[42];
    init_param_default[106] = flash[43];

    return 1;
}
