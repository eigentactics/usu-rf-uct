/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * dig_gain_check (libphy.a phy_tx_gain.o). */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

void dig_gain_check(uint16_t *gain, int16_t *dig)
{
    int8_t level = (int8_t)*(uint8_t *)dig;
    uint8_t step = (uint8_t)SLOT(220, uint32_t (*)(uint32_t))(*gain);
    uint8_t stop = (uint8_t)(step + 4);

    while (step < 4 && level > 0) {
        step++;
        level = (int8_t)(level - 8);
        if (step == stop) {
            break;
        }
    }
    *gain = (uint16_t)SLOT(224, uint32_t (*)(uint32_t))(step);
    *dig = level;
}
