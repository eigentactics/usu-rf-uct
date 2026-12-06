/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void set_channel_rfpll_freq(int32_t channel, uint32_t mode, uint32_t zero);

uint32_t chip_v7_set_chan_ana(uint32_t channel)
{
    uint8_t ch = (uint8_t)channel;

    set_channel_rfpll_freq((int8_t)ch, phy_param[243], 0);
    phy_param[498] = ch;
    return ch;
}
