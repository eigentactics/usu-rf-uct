/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * phy_freq_correct (libphy.a phy_reg.o). */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

void phy_freq_correct(uint32_t enable, uint32_t correction)
{
    uint8_t on = (uint8_t)enable;
    int16_t corr = (int16_t)correction;

    if (on != 0) {
        int32_t offset = (corr * 2) / 5;
        uint32_t select;

        REG(0x6001d030) = (REG(0x6001d030) & 0xfffffc00) | 250;
        REG(0x60006090) = (REG(0x60006090) & 0xfffffe00) | 250;
        REG(0x60006070) &= 0xbfffffff;
        REG(0x60006064) = (REG(0x60006064) & 0xfff00000) | 0xf4240;
        REG(0x60006068) = (REG(0x60006068) & 0xfff00000) | (uint32_t)(offset + 0xf4240);
        if (offset > 100) {
            select = 2;
        } else if (offset < -100) {
            select = 61;
        } else {
            select = 31;
        }
        REG(0x6001c850) = (REG(0x6001c850) & 0xffff81ff) | (select << 9);
        REG(0x6001c850) = (REG(0x6001c850) & 0xfffffe00) | ((uint32_t)offset & 0x1ff);
        REG(0x6001cc98) = (REG(0x6001cc98) & 0xfffffc00) | ((uint32_t)offset & 0x3ff);
    } else {
        REG(0x6001d030) &= 0xfffffc00;
        REG(0x60006090) &= 0xfffffe00;
        REG(0x60006070) |= 0x40000000;
        REG(0x6001c850) = (REG(0x6001c850) & 0xffff81ff) | 0x3e00;
        REG(0x6001c850) &= 0xfffffe00;
        REG(0x6001cc98) &= 0xfffffc00;
    }
}
