/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_tx_cal.o .text.tx_pwctrl_init_cal. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint8_t rodata_CSWTCH_87[];   /* retail static storage: .rodata.CSWTCH$87 (rodata, 3 bytes) */
extern void set_channel_rfpll_freq(int32_t channel, uint32_t mode, int32_t offset);
extern void rfcal_pwrctrl(uint32_t target, uint8_t *code, uint32_t one, uint32_t step, uint8_t *sample,
                          uint32_t limit, int32_t prev, uint32_t zero);

void tx_pwctrl_init_cal(uint32_t mode, uint32_t result_addr, uint32_t power_addr, uint32_t sample_addr)
{
    uint8_t *result = (uint8_t *)result_addr;
    uint8_t *power = (uint8_t *)power_addr;
    uint8_t *sample = (uint8_t *)sample_addr;
    uint8_t m = (uint8_t)mode;
    uint8_t code = 56;
    uint32_t target, base, high, low, step;
    uint32_t i;
    uint8_t adj;
    int32_t first;

    if (m == 0) {
        target = 128;
        base = 15;
        high = 28;
        low = 8;
        step = 40;
    } else {
        SLOT(0x100, void (*)(uint8_t *, uint32_t))(phy_param + 0x158, 6);
        target = 32;
        base = 19;
        high = 40;
        low = 12;
        step = 6;
    }

    for (i = 0; i < 3; i++) {
        uint8_t chan = rodata_CSWTCH_87[i];
        uint8_t measured;

        set_channel_rfpll_freq((int8_t)chan, phy_param[243], 0);
        if (m == 0)
            SLOT(0x100, void (*)(uint8_t *, uint32_t))(phy_param + 0x158, chan);
        rfcal_pwrctrl(target, &code, 1, step, sample, 224, (int8_t)phy_param[216], 0);
        measured = *sample;
        result[i] = measured;
        phy_param[216] = (uint8_t)(step + measured);
        sample++;
    }

    first = (int8_t)result[0];
    if (first < (int32_t)low || first > (int32_t)high) {
        adj = (uint8_t)SLOT(0x28, uint32_t (*)(int32_t, int32_t, int32_t))((int8_t)(result[0] - base), 40, -40);
        *power = (uint8_t)(adj + code);
        result[0] = (uint8_t)(result[0] - adj);
        result[1] = (uint8_t)(result[1] - adj);
        result[2] = (uint8_t)(result[2] - adj);
    } else {
        *power = code;
    }
}
