/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_tx_gain.o .text.bt_chan_pwr_interp. */
#include <stdint.h>

uint32_t bt_chan_pwr_interp(uint32_t addr, uint32_t channel)
{
    const uint8_t *pwr = (const uint8_t *)addr;
    uint8_t ch = (uint8_t)channel;
    int32_t round;
    int32_t acc;

    if (ch > 37) {
        acc = ((int8_t)pwr[2] - (int8_t)pwr[1]) * (ch - 37) + 12;
        return (uint8_t)(acc / 25 + pwr[1]);
    }
    round = ch <= 12 ? -12 : 12;
    acc = ((int8_t)pwr[1] - (int8_t)pwr[0]) * (ch - 12) + round;
    return (uint8_t)(acc / 25 + pwr[0]);
}
