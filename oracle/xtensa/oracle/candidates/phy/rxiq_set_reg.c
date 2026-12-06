/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_reg.o .text.rxiq_set_reg. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t rxiq_set_reg(uint32_t value, uint32_t mode)
{
    uint8_t m = (uint8_t)mode;
    uint8_t byte = (uint8_t)value;
    int32_t limit;

    if (m != 0) {
        byte = (uint8_t)((int8_t)byte / 2);
        limit = 15;
    } else {
        limit = 31;
    }
    if ((int8_t)byte > limit)
        byte = (uint8_t)limit;
    else if ((int8_t)byte < -limit)
        byte = (uint8_t)-limit;

    if (m != 0) {
        REG(0x6000607c) = (REG(0x6000607c) & 0xffe0ffff) | ((uint32_t)(byte & 0x1f) << 16);
        return (uint8_t)(byte << 1);
    }
    REG(0x6000607c) = (REG(0x6000607c) & 0xf81fffff) | ((uint32_t)(byte & 0x3f) << 21);
    return byte;
}
