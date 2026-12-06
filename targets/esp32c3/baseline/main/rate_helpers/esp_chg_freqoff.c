/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t init_param_default[128];

extern void read_flash_init_para(uint32_t address, uint8_t *buffer);
extern void write_flash_init_para(uint32_t address, uint8_t *buffer);
extern uint32_t esp_crc8(uint8_t *buffer, uint32_t length);
extern void register_chipv7_phy_init_param(uint8_t *buffer);
extern void chip_v7_set_chan_offset(uint32_t offset);
extern int phy_printf(const char *format, ...);

static int32_t rv32_signed(uint32_t value)
{
    if (value <= INT32_MAX)
        return (int32_t)value;
    return -1 - (int32_t)(UINT32_MAX - value);
}

uint32_t esp_chg_freqoff(uint32_t ppm, uint32_t address)
{
    _Alignas(16) uint8_t image[144];
    _Alignas(16) uint8_t readback[144];

    read_flash_init_para(address, image);
    for (unsigned i = 0; i < 128; ++i)
        ((volatile uint8_t *)init_param_default)[i] = image[8 + i];

    uint32_t crc = esp_crc8(init_param_default, 127);
    if (crc != init_param_default[127]) {
        return (uint32_t)phy_printf(
            "esp_chg_freqoff fail,init bin crc error! err_code=1\n");
    }

    uint32_t product = ppm * UINT32_C(0xfffff64c);
    int32_t rounded = rv32_signed(product) / 1000 + 4;

    /* Only the low byte of the shifted result is stored. */
    uint8_t offset = (uint8_t)((uint32_t)rounded >> 3);
    init_param_default[76] = offset;
    init_param_default[75] = (offset != 0);

    init_param_default[127] = (uint8_t)esp_crc8(init_param_default, 127);
    register_chipv7_phy_init_param(init_param_default);
    chip_v7_set_chan_offset(0);

    for (unsigned i = 0; i < 128; ++i)
        ((volatile uint8_t *)image)[8 + i] = init_param_default[i];

    write_flash_init_para(address, image);
    read_flash_init_para(address, readback);

    for (unsigned i = 0; i < 144; ++i) {
        if (image[i] != readback[i]) {
            return (uint32_t)phy_printf(
                "esp_chg_freqoff fail, %dppm, 0x%x,err_code=2\n",
                rv32_signed(ppm), address);
        }
    }

    return (uint32_t)phy_printf(
        "esp_chg_freqoff ok, %dppm, %d, %d, 0x%x\n",
        rv32_signed(ppm), (int)init_param_default[75],
        (int)init_param_default[76], address);
}
