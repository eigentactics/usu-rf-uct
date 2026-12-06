/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern void spi_flash_attach(uint32_t config, bool legacy);
extern int esp_rom_spiflash_write(uint32_t address, const uint32_t *source,
                                 int32_t length);
extern int phy_printf(const char *format, ...);

/* Keep the external memset call even when compiling with builtins enabled. */
extern void *flash_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t input_word __attribute__((__may_alias__));

uint32_t write_flash(void *input)
{
    const volatile input_word *words = input;
    uint32_t buffer[30];

    spi_flash_attach(0, false);
    uint32_t length = words[1];
    uint32_t address = words[0];
    flash_memset(buffer, 0, sizeof buffer);

    if (length > sizeof buffer)
        return (uint32_t)phy_printf("ERROR:LENGTH EXCEED 120 BYTES\r\n");

    if ((address & 3u) != 0)
        return (uint32_t)phy_printf("ERROR:ADDR MUST BE 4 BYTES ALIGNED\r\n");

    unsigned char *bytes = (unsigned char *)buffer;
    for (uint32_t i = 0; i < length; ++i)
        bytes[i] = (unsigned char)words[i + 2u];

    (void)esp_rom_spiflash_write(address, buffer, (int32_t)length);
    return (uint32_t)phy_printf("FLASH WRITE OK\r\n");
}
