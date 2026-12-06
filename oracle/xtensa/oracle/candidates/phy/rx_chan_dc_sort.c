/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_rx_cal.o .text.rx_chan_dc_sort. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef uint32_t (*dist_fn)(int32_t);

/* For each of the 14 channels whose tag is not 1, take the DC word of the nearest channel
 * (distance through table slot 0xec) carrying the preferred tag: 1 if any channel has tag 1,
 * otherwise 2.  The copy keeps the upper 16 bits and the low 9 bits of that word. */
void rx_chan_dc_sort(uint32_t samples_addr, uint32_t tags_addr)
{
    uint32_t *samples = (uint32_t *)samples_addr;
    const uint8_t *tags = (const uint8_t *)tags_addr;
    uint8_t count = 0;
    uint32_t want;
    uint32_t i, j;

    for (i = 0; i < 14; i++) {
        if (tags[i] == 1)
            count++;
    }
    want = count ? 1 : 2;

    for (i = 0; i < 14; i++) {
        uint8_t best;
        uint8_t best_dist;
        uint32_t w;

        if (tags[i] == 1)
            continue;
        best = (uint8_t)i;
        best_dist = 20;
        for (j = 0; j < 14; j++) {
            if (tags[j] == want) {
                uint8_t d = (uint8_t)SLOT(0xec, dist_fn)((int32_t)(i - j));
                if ((int8_t)d < (int8_t)best_dist) {
                    best = (uint8_t)j;
                    best_dist = d;
                }
            }
        }
        w = samples[(int8_t)best];
        samples[i] = (uint32_t)(((int32_t)w >> 16) << 16) | (w & 0x1ff);
    }
}
