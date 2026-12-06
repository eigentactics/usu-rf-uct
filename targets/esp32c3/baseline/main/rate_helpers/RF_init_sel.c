/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t init_param_default[128];
extern void read_flash_init_para(uint32_t address, uint8_t *dest);
extern uint32_t esp_crc8(const uint8_t *data, uint32_t length);
extern void phy_init(void);
extern int phy_printf(const char *format, ...);

/* Keep the external memset call even when compiling with builtins enabled. */
extern void *rf_init_memset(void *, int, size_t) __asm__("memset");

uint32_t RF_init_sel(uint32_t selector, uint32_t flash_addr)
{
    _Alignas(4) uint8_t factory[128];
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

    if (selector != 0) {
        read_flash_init_para(flash_addr + 8u, p);
        uint32_t crc = esp_crc8(p, 127u);

        phy_printf("crc8_init:0x%x,0x%x\n",
                   (unsigned int)p[127], (unsigned int)(int8_t)crc);
        if ((uint32_t)p[127] != crc) {
            return (uint32_t)phy_printf(
                "esp init data is from flash,init bin crc error! err_code=%d\n",
                1);
        }

        phy_printf("esp init data is from flash,RF_init_sel:%d,flash_addr:0x%x\n",
                   (int32_t)selector, (unsigned int)flash_addr);
    } else {
        volatile uint8_t *const dest = p;

        for (size_t i = 0; i < sizeof factory; ++i)
            dest[i] = factory[i];

        phy_printf("esp init data is from factory bin,RF_init_sel:%d\n", 0);
    }

    phy_init();

    return (uint32_t)phy_printf(
        "v=%d,c=%d, p=%d,%d,%d,%d,%d,%d, %d,%d,%d,%d,%d,%d,%d,%d,"
        "fcc=%d freq=%d,%d,crc=%d\n",
        p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7],
        p[8], p[9], p[10], p[11], p[12], p[13], p[14], p[15],
        p[16], p[75], p[76], p[127]);
}
