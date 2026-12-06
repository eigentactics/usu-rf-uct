/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t phy_param[844];
extern void read_cmd(void);
extern int phy_printf(const char *, ...);

/* Keep both calls to the external memset symbol. */
extern void *external_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint16_t load_phy_halfword(size_t offset)
{
    return *(const volatile alias_u16 *)(const void *)(phy_param + offset);
}

static void store_le16(uint8_t *dst, uint16_t value)
{
    dst[0] = (uint8_t)value;
    dst[1] = (uint8_t)(value >> 8);
}

uint32_t esp_wr_efuse_data(uint32_t verbose)
{
    uint8_t buffers[2][32];
    uint8_t *const wr = buffers[0];
    uint8_t *const rd = buffers[1];
    const volatile uint8_t *const phy = phy_param;

    external_memset(wr, 0, 32);
    external_memset(rd, 0, 32);

    const uint8_t flags = phy[516];
    wr[0] = flags;

    if ((flags & 0x0fu) == 1u) {
        wr[1] = phy[517];
        for (size_t i = 0; i < 6; ++i)
            wr[2 + i] = phy[518 + i];
        store_le16(wr + 12, load_phy_halfword(524));
        for (size_t i = 0; i < 9; ++i)
            wr[16 + i] = phy[344 + i];
    }

    if ((flags & 0xf0u) == 0x10u) {
        wr[8] = phy[380];
        wr[9] = phy[377];
        store_le16(wr + 10, load_phy_halfword(378));
        store_le16(wr + 14, load_phy_halfword(526));
    }

    for (size_t i = 0; i < 32; i += 4) {
        volatile uint32_t *const reg =
            (volatile uint32_t *)((uintptr_t)0x60008800u + i);
        *reg = (uint32_t)wr[i]
             | ((uint32_t)wr[i + 1] << 8)
             | ((uint32_t)wr[i + 2] << 16)
             | ((uint32_t)wr[i + 3] << 24);
    }

    read_cmd();

    for (size_t i = 0; i < 32; i += 4) {
        const volatile uint32_t *const reg =
            (const volatile uint32_t *)((uintptr_t)0x6000895cu + i);
        rd[i]     = (uint8_t)*reg;
        rd[i + 1] = (uint8_t)(*reg >> 8);
        rd[i + 2] = (uint8_t)(*reg >> 16);
        rd[i + 3] = (uint8_t)(*reg >> 24);
    }

    unsigned int mismatch = 0;
    for (size_t i = 0; i < 32; ++i)
        mismatch |= (wr[i] != rd[i]);

    if (verbose == 1u) {
        for (int i = 0; i < 32; ++i)
            phy_printf("%d,wr_rd:%x,%x\n", i,
                       (unsigned int)wr[i], (unsigned int)rd[i]);
    }

    if (mismatch == 0u)
        return (uint32_t)phy_printf("esp_wr_efuse_data pass!res=0x%x\n", 0u);
    return (uint32_t)phy_printf("esp_wr_efuse_data fail!res=0x%x\n", 1u);
}
