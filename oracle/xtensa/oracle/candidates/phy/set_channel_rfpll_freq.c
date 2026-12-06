/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint32_t phy_param[];
extern void set_rf_freq_offset(uint32_t mode, uint32_t freq, int32_t offset);
extern void set_chan_freq_sw_start(uint32_t channel, int32_t offset, uint32_t mode);

uint32_t set_channel_rfpll_freq(uint32_t channel, uint32_t mode, uint32_t offset)
{
    uint8_t m = (uint8_t)mode;
    int16_t o = (int16_t)offset;
    uint32_t freq = SLOT(0x1d4, uint32_t (*)(int32_t))((int8_t)channel);

    if ((phy_param[72] & 0x20) == 0) {
        set_rf_freq_offset(m, freq, o);
    } else {
        set_chan_freq_sw_start((uint8_t)(freq - 2400), o, m);
    }
    return freq;
}
