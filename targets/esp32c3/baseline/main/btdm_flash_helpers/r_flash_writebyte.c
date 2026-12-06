/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The linker must make the original .LANCHOR0 word visible to this
 * translation unit. A local symbol in a separate object cannot resolve it.
 */
extern volatile uint32_t flash_base_word __asm__("w59_flash_LANCHOR0");

uint32_t r_flash_writebyte(uint32_t offset, uint32_t value)
{
    uint32_t address = offset + flash_base_word;
    *(volatile unsigned char *)(uintptr_t)address = (unsigned char)value;
    return address;
}
