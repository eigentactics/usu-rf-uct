/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_feature.o .text.phy_txtone_start. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void set_rf_freq_offset(uint32_t mode, uint32_t freq, int32_t offset);
extern void target_power_backoff(int32_t value);
extern void start_tx_tone_step(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f);

void phy_txtone_start(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    int32_t backoff;
    uint32_t first;
    uint32_t field;
    uint32_t gain;

    set_rf_freq_offset(phy_param[243], (uint16_t)arg0, (int16_t)arg1);
    backoff = (int16_t)((uint8_t)arg2 - 12);
    if (backoff > 127)
        backoff = 127;
    target_power_backoff(backoff);

    first = REG(0x60006000);
    REG(0x60006000) = REG(0x60006000) | 2;
    field = (first & 0x03fc0000) >> 18;
    REG(0x60006000) = ((uint32_t)(uint8_t)(field + 9) << 10) | (REG(0x60006000) & 0xfffc03ff);

    SLOT(0xbc, void (*)(uint32_t))(0);
    SLOT(0xbc, void (*)(uint32_t))(1);
    gain = SLOT(0x28, uint32_t (*)(int32_t, uint32_t, uint32_t))(40 - (int8_t)phy_param[0x1c3], 120, 0);
    start_tx_tone_step(1, 0, (uint8_t)gain, 0, 0, 0);
}
