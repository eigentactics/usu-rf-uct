/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void spi_flash_attach(uint32_t config, bool legacy);
extern int esp_rom_spiflash_erase_sector(uint32_t sector);
extern int esp_rom_spiflash_write(uint32_t dest_addr, const uint32_t *src,
                                  int32_t len);

uint32_t write_flash_init_para(uint32_t flash_addr, uint32_t src_addr)
{
    spi_flash_attach(0, false);
    (void)esp_rom_spiflash_erase_sector(flash_addr >> 12);
    return (uint32_t)esp_rom_spiflash_write(
        flash_addr, (const uint32_t *)(uintptr_t)src_addr, 144);
}
