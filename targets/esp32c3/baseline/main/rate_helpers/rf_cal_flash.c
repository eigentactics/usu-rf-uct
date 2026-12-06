/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int32_t spi_flash_read(size_t src_addr, void *dest, size_t size);
extern int32_t esp_rom_spiflash_erase_sector(uint32_t sector_num);
extern int32_t esp_rom_spiflash_write(uint32_t dest_addr,
                                      const uint32_t *src, int32_t len);

uint32_t rf_cal_flash(uint32_t mode, uint32_t buffer_addr, uint32_t enabled)
{
    if (enabled == 0)
        return mode;

    if (mode == 0)
        return (uint32_t)spi_flash_read(0xFC000u,
                                        (void *)(uintptr_t)buffer_addr, 1894);

    (void)esp_rom_spiflash_erase_sector(252u);
    return (uint32_t)esp_rom_spiflash_write(
        0xFC000u, (const uint32_t *)(uintptr_t)buffer_addr, 1894);
}
