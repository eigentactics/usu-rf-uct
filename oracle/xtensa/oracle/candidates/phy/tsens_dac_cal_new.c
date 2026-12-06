/* Written by a Claude subagent (writer batch 1, 2026-12-05) from the pinned ESP32-S3 retail
 * disassembly of libphy.a phy_tsens.o .text.tsens_dac_cal_new. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
#define I2C_WRITE_MASK SLOT(0x198, void (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))

/* 6-byte entries: byte 1 is the entry's DAC code, halfwords at 2 and 4 its temperature range */
extern uint8_t phy_tsens_attribute[];

uint32_t tsens_dac_cal_new(uint32_t temperature, uint32_t index)
{
    int16_t t = (int16_t)temperature;
    const uint8_t *e = phy_tsens_attribute + (uint8_t)index * 6;
    uint32_t dac;

    if (!(t < *(const int16_t *)(e + 2)) && !(*(const int16_t *)(e + 4) < t))
        return e[1];

    if (t > 99)
        dac = 5;
    else if (t > 79)
        dac = 7;
    else if (t >= -9)
        dac = 15;
    else if (t >= -29)
        dac = 11;
    else
        dac = 10;
    I2C_WRITE_MASK(105, 0, 6, 3, 0, dac);
    return dac;
}
