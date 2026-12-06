/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern void spi_flash_attach(uint32_t config, bool legacy);
extern int spi_flash_read(uint32_t address, uint32_t *buffer, int32_t length);
extern int phy_printf(const char *, ...);

/* Keep the external memset call even when built-in expansion is enabled. */
extern void *flash_buffer_memset(void *, int, size_t) __asm__("memset");

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t read_flash(void *arg)
{
    uint32_t buffer[256];
    const unsigned char *request = arg;
    const unsigned char *bytes = (const unsigned char *)buffer;

    spi_flash_attach(0, false);
    const uint32_t address = load_le32(request);
    const uint32_t length = load_le32(request + 4);
    flash_buffer_memset(buffer, 0, sizeof buffer);

    if (length > sizeof buffer)
        return (uint32_t)phy_printf("Error: data length > %d\r\n", 1024);

    (void)spi_flash_read(address, buffer, (int32_t)length);
    phy_printf("READ FLASH 0x%08x, length: %d :\r\n",
               (unsigned int)address, (int)length);

    for (uint32_t i = 0; i < length; ++i)
        phy_printf("%02x ", (unsigned int)bytes[i]);

    return (uint32_t)phy_printf("\r\nFLASH READ END.\r\n");
}
