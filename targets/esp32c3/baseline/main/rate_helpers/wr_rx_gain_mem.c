/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

/* Keep these as calls to the external memcpy, not compiler builtins. */
extern void *rx_gain_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t rx_gain_halfword __attribute__((__may_alias__));
typedef uint32_t (*rx_gain_writer)(uint32_t, uint32_t, uint32_t);

static const uint8_t rx_gain_rodata[] = {
    0x07, 0x10, 0x0a, 0x0b, 0x04, 0x06, 0x03, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x02, 0x02, 0x05, 0x06, 0x0c, 0x0d, 0x0e, 0x0a,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0xa0, 0x84, 0x8e, 0xe6, 0xee, 0xd0, 0xd4, 0xf2,
    0xa0, 0x84, 0x8e, 0xe8, 0xee, 0xd2, 0xf2, 0xf8,
    0xfe, 0x00, 0x00, 0x00, 0x06, 0x0c, 0x0a, 0x0d,
    0x0c, 0x09, 0x04, 0x04, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x03, 0x02, 0x01, 0x00,
    0x08, 0x08, 0x0e, 0x0d, 0x0c, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00
};

static inline uint32_t rx_gain_load_word(uint32_t base, uint32_t index)
{
    uintptr_t address = (uintptr_t)(base + 4u * index);

    if (address >= 0x60000000u && address <= 0x600cffffu)
        return *(volatile uint32_t *)address;
    return *(const uint32_t *)address;
}

uint32_t wr_rx_gain_mem(uint32_t bank, uint32_t generate,
                       uint32_t gain_bytes, uint32_t primary_words,
                       uint32_t count_words, uint32_t alternate_words,
                       uint32_t limit, uint32_t packed_words)
{
    struct {
        uint32_t codes[3];
        uint8_t widths[16];
        uint8_t starts[16];
    } local;
    const unsigned char *code_bytes = (const unsigned char *)&local;
    const uint32_t bank_offset = bank ? 80u : 0u;
    const uint32_t bank_bits = bank ? 3u : 0u;

    local.codes[0] = 0x00010000u;
    local.codes[1] = 0x000d0005u;
    local.codes[2] = 0x001f001du;
    rx_gain_memcpy(local.widths, rx_gain_rodata, 15);
    uint32_t result =
        (uint32_t)(uintptr_t)rx_gain_memcpy(local.starts, rx_gain_rodata + 16, 15);

    uint8_t split = (uint8_t)(local.widths[0] + local.widths[1] +
                              local.widths[2] + local.widths[3] +
                              local.widths[4]);
    uint8_t entry = generate ? split : 0;
    uint8_t group = generate ? 5 : 0;
    uint8_t step = local.starts[group];

    while ((uint32_t)entry < limit) {
        uint32_t packed;

        if (generate) {
            int end = (int)local.widths[group] + (int8_t)local.starts[group];

            if ((int)step >= end && group <= 6) {
                ++group;
                step = local.starts[group];
            }

            uint32_t code = code_bytes[2u * (step / 6u)];
            uint32_t gain =
                *(const uint8_t *)(uintptr_t)(gain_bytes + group);
            packed = (gain << 8) | (uint8_t)((code << 3) + step % 6u);
        } else {
            uint32_t pair = rx_gain_load_word(packed_words, entry >> 1);
            packed = (uint16_t)(pair >> (16u * (entry & 1u)));

            uint32_t gain =
                *(const uint8_t *)(uintptr_t)(gain_bytes + group);
            if ((packed & 0xff00u) != (gain << 8))
                ++group;
        }

        uint32_t primary;
        if (bank || entry < split) {
            primary = rx_gain_load_word(primary_words, group);
        } else {
            uint16_t index =
                (uint16_t)(3 * (int)(int8_t)phy_param.channel - 8 + group);
            primary = rx_gain_load_word(alternate_words, index);
        }

        uint32_t secondary = 0x01000100u;
        uint32_t trim = 0;
        if (!bank) {
            uint32_t count = 0;
            for (unsigned bit = 3; bit < 9; ++bit)
                count += (packed >> bit) & 1u;

            secondary = rx_gain_load_word(count_words, count > 3 ? 3 : count);

            /* RX IQ pair rxiq[0] or rxiq[1] */
            unsigned offset = (packed & 0xf8u) ? offsetof(struct phy_param, rxiq[1])
                                               : offsetof(struct phy_param, rxiq[0]);
            uint32_t raw =
                *(const rx_gain_halfword *)(const void *)(PHY_PARAM_BYTES + offset);
            trim = ((raw >> 7) << 6) | (raw & 0x3fu);
        }

        uint32_t high = secondary >> 16;
        uint32_t word0 = (packed << 17) + ((primary >> 16) << 8) + (high >> 1);
        uint32_t word1 = ((primary & 0xffffu) << 22) + (high << 31) +
                         ((secondary & 0xffffu) << 13) +
                         ((trim << 2) & 0x1ffcu) + bank_bits;

        rx_gain_writer write_entry = (rx_gain_writer)PHY_FUN(g_phyFuns, write_gain_mem);
        result = write_entry(word0, word1, (uint8_t)(entry + bank_offset));

        if (generate)
            ++step;
        ++entry;
    }

    return result;
}
