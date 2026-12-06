/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a .text.bt_txpwr_freq. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

extern uint32_t bt_chan_pwr_interp(uint32_t arg, uint32_t chan);

void bt_txpwr_freq(uint32_t arg)
{
    const uint8_t *p = (const uint8_t *)arg;
    uint32_t i;

    for (i = 0; i < 85; i++) {
        uint8_t base = p[1];
        uint32_t pwr = bt_chan_pwr_interp(arg, i);

        REG(0x6000e0c4) = (REG(0x6000e0c4) & 0xffffff00) | (i * 3);
        REG(0x6000e148) = (REG(0x6000e0c0) & 0xff00ffff) | ((uint32_t)(uint8_t)(base - pwr) << 16);
        REG(0x6000e0c4) |= 0x200;
        REG(0x6000e0c4) &= 0xfffffdff;
    }
}
