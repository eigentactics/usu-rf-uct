/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/regs.h"

extern void *pbus_memcpy(void *, const void *, size_t) __asm__("memcpy");
/* save_pbus_reg returns its incoming a0 unchanged (save_pbus_reg.c). Retail
 * set_pbus_mem tail-calls it (+0x1d0: auipc t1; jr t1) with a0 still holding
 * the FE base through which it wrote the PBUS command/data registers
 * (sw a5,204(a0); lw a5,200(a0)), so set_pbus_mem returns DR_REG_FE_BASE. */
extern uint32_t save_pbus_reg_with_a0(uint32_t incoming_a0) __asm__("save_pbus_reg");

_Alignas(uint32_t) static const uint8_t pbus_rodata[68] = {
    0x00, 0x01, 0x00, 0x01, 0x00, 0x01, 0x00, 0x01,
    0xff, 0x09, 0x07, 0x00, 0xff, 0x13, 0x17, 0x00,
    0x00, 0x00, 0xf5, 0x00, 0x00, 0x00, 0xf6, 0x00,
    0xff, 0x03, 0x04, 0x00, 0xff, 0xf9, 0x14, 0x00,
    0xff, 0x01, 0x18, 0x00, 0xff, 0x01, 0x48, 0x00,
    0x00, 0x00, 0xf0, 0x00, 0x00, 0x00, 0xf1, 0x00,
    0x00, 0x00, 0xf2, 0x00, 0x00, 0x00, 0xf4, 0x00,
    0xff, 0xf9, 0x14, 0x00, 0xff, 0xff, 0x44, 0x00,
    0x00, 0x00, 0xf3, 0x00
};

uint32_t set_pbus_mem(void)
{
    static const struct {
        uint8_t word;
        uint8_t count;
    } blocks[12] = {
        {20, 4}, { 2, 2},
        {28, 8}, { 4, 2},
        {14, 3}, { 6, 2},
        {24, 4}, { 8, 2},
        {36, 8}, {10, 2},
        {17, 3}, {12, 2}
    };

    uint32_t words[44];
    volatile uint32_t *const command =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xc8u);
    volatile uint32_t *const data =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xccu);

    pbus_memcpy(words + 20, pbus_rodata + 8, 16);
    words[2] = 0x000401ffu;
    words[3] = 0x001401ffu;

    pbus_memcpy(words + 28, pbus_rodata + 24, 32);
    words[4] = 0x000401ffu;
    words[5] = 0x001401ffu;

    pbus_memcpy(words + 14, pbus_rodata + 56, 12);
    words[6] = 0x004401ffu;
    words[7] = 0x005401ffu;
    words[24] = 0x000709ffu;
    words[26] = 0x00f50000u;
    words[27] = 0x00f60000u;
    words[8] = 0x000401ffu;
    words[9] = 0x001401ffu;

    for (unsigned i = 0; i < 8; ++i)
        words[36 + i] = words[28 + i];

    words[10] = 0x000401ffu;
    words[11] = 0x001401ffu;
    words[18] = 0x0044ffffu;
    words[19] = 0x00f30000u;
    words[12] = 0x004401ffu;
    words[13] = 0x005401ffu;
    words[25] = 0x001717ffu;
    words[17] = 0x0014fdffu;
    words[37] = 0x0014fdffu;
    words[39] = 0x004801ffu;

    uint32_t start = 0;
    for (unsigned i = 0; i < 12; ++i) {
        volatile uint32_t *const range = (volatile uint32_t *)(uintptr_t)
            ((DR_REG_FE_BASE + 0xe0u) + 4u * (i / 2u));
        const unsigned shift = 16u * (i & 1u);
        const uint32_t end = start + blocks[i].count;
        const uint32_t packed = (((end - 1u) << 8) | start) & 0xffffu;

        uint32_t value = *range;
        *range = (value & ~(0xffffu << shift)) | (packed << shift);

        for (uint32_t j = 0; j < blocks[i].count; ++j) {
            const uint32_t address = ((start + j + 512u) << 8) & 0x3ff00u;
            *data = words[blocks[i].word + j];
            value = *command;
            *command = (value & 0xfffc00ffu) | address;
            value = *command;
            *command = value & 0xfffcffffu;
        }

        start = end;
    }

    return save_pbus_reg_with_a0((uint32_t)DR_REG_FE_BASE);
}
