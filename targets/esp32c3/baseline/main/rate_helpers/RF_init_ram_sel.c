/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t init_param_default[128];

extern void read_ram_init_para(uint32_t ram_addr, uint8_t *dst);
/* The comparison uses the full ABI return word, not a truncated byte. */
extern int32_t esp_crc8(const uint8_t *data, uint32_t length);
extern void register_chipv7_phy_init_param(uint8_t *data);
extern void phy_init(void);
extern int phy_printf(const char *format, ...);

/* Keep the external memset call even when compiling with builtins enabled. */
extern void *rf_init_memset(void *dst, int value, size_t size)
    __asm__("memset");

uint32_t RF_init_ram_sel(uint32_t selection, uint32_t ram_addr)
{
    uint8_t factory[128];
    uint8_t *const p = init_param_default;

    rf_init_memset(factory, 0, sizeof factory);
    factory[0] = 2;
    factory[2] = 0x52;
    factory[3] = 0x52;
    factory[4] = 0x50;
    factory[5] = 0x4c;
    factory[6] = 0x4c;
    factory[7] = 0x48;
    factory[8] = 0x4c;
    factory[9] = 0x48;
    factory[10] = 0x48;
    factory[11] = 0x46;
    factory[12] = 0x4a;
    factory[13] = 0x46;
    factory[14] = 0x46;
    factory[15] = 0x44;

    if (selection != 0) {
        read_ram_init_para(ram_addr, p);
        const int32_t crc = esp_crc8(p, 127);
        const int crc_low = (uint8_t)crc;

        phy_printf("crc8_init:0x%x,0x%x\n", (unsigned int)p[127],
                   (unsigned int)(crc_low < 128 ? crc_low : crc_low - 256));

        if ((int32_t)p[127] != crc) {
            return (uint32_t)phy_printf(
                "esp init data is from flash,init bin crc error! err_code=%d\n",
                1);
        }

        phy_printf("esp init data is from ram,RF_init_sel:%d,ram_addr:0x%x\n",
                   (int32_t)selection, (unsigned int)ram_addr);
    } else {
        volatile uint8_t *const dst = p;
        for (size_t i = 0; i < sizeof factory; ++i)
            dst[i] = factory[i];

        phy_printf("esp init data is from factory bin,RF_init_sel:%d\n", 0);
    }

    register_chipv7_phy_init_param(p);
    phy_init();

    return (uint32_t)phy_printf(
        "v=%d,c=%d, p=%d,%d,%d,%d,%d,%d, "
        "%d,%d,%d,%d,%d,%d,%d,%d,fcc=%d freq=%d,%d,crc=%d\n",
        p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7],
        p[8], p[9], p[10], p[11], p[12], p[13], p[14], p[15],
        p[16], p[75], p[76], p[127]);
}
