/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void spi_flash_attach(uint32_t config, bool legacy);
extern int esp_rom_spiflash_erase_sector(uint32_t sector);
extern int phy_printf(const char *format, ...);

typedef uint32_t flash_arg_word __attribute__((__may_alias__));

uint32_t erase_flash(void *arg)
{
    spi_flash_attach(0, false);

    const flash_arg_word *words = arg;
    const uint32_t first_sector = words[0];
    const uint32_t sector_count = words[1];
    const uint32_t end_sector = first_sector + sector_count;

    if (end_sector > 1024u)
        return (uint32_t)phy_printf("ERROR:SECTOR OUT OF RANGE\r\n");

    for (uint32_t i = 0; i != sector_count; ++i)
        (void)esp_rom_spiflash_erase_sector(first_sector + i);

    return (uint32_t)phy_printf("ERASE OK\r\n");
}
