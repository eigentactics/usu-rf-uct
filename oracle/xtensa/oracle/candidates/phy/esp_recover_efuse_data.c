/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a .text.esp_recover_efuse_data. */
#include <stdint.h>
#include <string.h>

#define REG(a) (*(volatile uint32_t *)(a))

extern uint32_t phy_param[];   /* word-aligned, so the 16-bit fields use l16/s16 like retail */
#define PARAM ((uint8_t *)phy_param)
extern int phy_printf(const char *fmt, ...);

#define PARAM_U16(off) (*(uint16_t *)(PARAM + (off)))

void esp_recover_efuse_data(uint32_t a0)
{
    uint8_t block[32];
    uint32_t reg = 0x6000715c;
    uint8_t *p = block;
    uint8_t flags;
    int i;

    memset(block, 0, 32);
    for (i = 0; i < 8; i++) {
        p[0] = (uint8_t)REG(reg);
        p[1] = (uint8_t)(REG(reg) >> 8);
        p[2] = (uint8_t)(REG(reg) >> 16);
        p[3] = (uint8_t)(REG(reg) >> 24);
        reg += 4;
        p += 4;
    }

    flags = block[0];
    if (flags != 0) {
        PARAM[0x204] = flags;
        if ((flags & 0x0f) == 1) {
            PARAM[0x175] = block[1];
            PARAM[0x16f] = block[2];
            PARAM[0x170] = block[3];
            PARAM[0x171] = block[4];
            PARAM_U16(0x206) = (uint16_t)(block[9] | (block[10] << 8));
        }
        if ((flags & 0xf0) == 0x10) {
            PARAM[0x17c] = block[5];
            PARAM[0x179] = block[6];
            PARAM[0x17a] = block[7];
            PARAM[0x17b] = block[8];
            PARAM_U16(0x208) = (uint16_t)(block[11] | (block[12] << 8));
        }
    }

    if ((uint8_t)a0 == 1) {
        for (i = 0; i < 32; i++) {
            phy_printf("block10:%d,%d\n", i, block[i]);
        }
    }
}
