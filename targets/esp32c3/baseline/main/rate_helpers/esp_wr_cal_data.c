/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t init_param_default[128];

extern void read_macaddr_from_otp(uint8_t *);
extern void rf_cal_data_backup(void *);
extern uint32_t phy_get_rf_cal_version(void);
extern void phy_rfcal_data_check(uint32_t, void *, uint8_t *, uint32_t);
extern int esp_rom_spiflash_erase_sector(uint32_t);
extern int esp_rom_spiflash_write(uint32_t, const uint32_t *, uint32_t);
extern int phy_printf(const char *, ...);

uint32_t esp_wr_cal_data(uint32_t flash_addr)
{
    _Alignas(8) uint8_t mac[8];
    _Alignas(16) uint32_t cal_data[512];
    uint8_t *bytes = (uint8_t *)cal_data;

    read_macaddr_from_otp(mac);
    for (unsigned int i = 0; i < 6; ++i)
        bytes[4 + i] = mac[i];

    rf_cal_data_backup(cal_data);
    uint32_t version = phy_get_rf_cal_version();
    phy_rfcal_data_check(0, cal_data, init_param_default, version);

    (void)esp_rom_spiflash_erase_sector(flash_addr >> 12);
    (void)esp_rom_spiflash_write(flash_addr, cal_data, sizeof cal_data);
    return (uint32_t)phy_printf("write rf_cal_data done\n");
}
