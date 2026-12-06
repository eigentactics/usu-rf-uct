/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern uint8_t init_param_default[128];
extern uint8_t phy_param[844];

extern void spi_flash_attach(uint32_t, bool);
extern int spi_flash_read(uint32_t, void *, size_t);
/* Retail narrows the result itself (zext.b after the call), so the callee's a0 is taken
 * as a full word here and narrowed explicitly. */
extern uint32_t register_chipv7_phy(const void *, void *, uint32_t);
extern int esp_rom_spiflash_erase_sector(uint32_t);
extern int esp_rom_spiflash_write(uint32_t, const uint32_t *, int32_t);
extern int phy_printf(const char *, ...);

uint32_t test_rf_cal_level(uint32_t level, uint32_t flash_addr)
{
    _Alignas(16) uint32_t cal_data[512];
    volatile const uint32_t *const timer =
        (volatile const uint32_t *)(uintptr_t)0x60035000u;

    spi_flash_attach(0, false);
    (void)spi_flash_read(flash_addr, cal_data, sizeof cal_data);

    uint32_t start = *timer;
    *(volatile uint8_t *)&phy_param[0xe5] = 0;
    uint8_t check_fail = (uint8_t)register_chipv7_phy(init_param_default, cal_data, level);
    uint32_t elapsed = *timer - start;

    int result = phy_printf("%d, rf_cal_level=%d, check_fail=%d\n",
                            (int32_t)elapsed, (int32_t)level, (int)check_fail);

    if (level != 1 && check_fail != 0) {
        (void)esp_rom_spiflash_erase_sector(flash_addr >> 12);
        result = esp_rom_spiflash_write(flash_addr, cal_data,
                                         (int32_t)sizeof cal_data);
    }

    return (uint32_t)result;
}
