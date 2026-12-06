/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void spi_flash_attach(uint32_t, uint32_t);
extern uint32_t spi_flash_read(uint32_t, uint32_t, uint32_t);

uint32_t read_flash_init_para(uint32_t flash_addr, uint32_t dest_addr)
{
    spi_flash_attach(0, 0);
    return spi_flash_read(flash_addr, dest_addr, 144);
}
