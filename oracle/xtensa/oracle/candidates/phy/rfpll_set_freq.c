/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_rfpll.o .text.rfpll_set_freq. */
#include <stdint.h>

void rfpll_set_freq(uint32_t freq, uint32_t selector, uint32_t offset, uint32_t out_addr)
{
    uint8_t *out = (uint8_t *)out_addr;
    uint8_t sel = (uint8_t)selector;
    int32_t ref;
    int32_t step;
    int32_t rem;
    uint8_t q;

    if (sel == 1)
        ref = 26;
    else if (sel == 2)
        ref = 32;
    else
        ref = 40;
    step = ref * 3000;
    rem = (int32_t)((freq * 1000 + (int16_t)offset) * 4) - step * 32;

    q = (uint8_t)(rem / step);
    out[0] = q;
    rem = (rem - q * step) << 8;
    q = (uint8_t)(rem / step);
    out[1] = q;
    rem = (rem - q * step) << 8;
    out[2] = (uint8_t)(rem / step);
}
