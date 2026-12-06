/* Written by a Claude subagent (writer batch 0) from the pinned ESP32-S3 retail disassembly
 * of libphy.a ram_tsens_temp_read_new. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint8_t phy_param[];
extern uint8_t phy_tsens_attribute[];       /* 6-byte entries; byte 0 is a signed offset */
extern uint32_t tsens_dac_to_index(uint32_t dac);
extern uint32_t tsens_dac_cal_new(uint32_t temperature, uint32_t index);

uint32_t ram_tsens_temp_read_new(void)
{
    uint32_t dac, raw, temperature;

    dac = SLOT(0x188, uint32_t (*)(uint32_t, uint32_t, uint32_t))(105, 0, 6);
    phy_param[170] = (uint8_t)tsens_dac_to_index(dac & 0xf);
    raw = SLOT(0x1e4, uint32_t (*)(void))();
    temperature = SLOT(0x1f4, uint32_t (*)(uint32_t, int32_t))(
        raw, (int8_t)phy_tsens_attribute[phy_param[170] * 6]);
    tsens_dac_cal_new(temperature, phy_param[170]);
    return temperature;
}
