/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_init.o .text.phy_rfcal_data_sub. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef uint32_t (*load_word_fn)(uint32_t);

/* mode != 0: store the first 0x2e4 bytes of phy_param, word by word little-endian, at base + 12.
 * mode == 0: reload each word of phy_param through the phy-function table slot 0x98. */
void phy_rfcal_data_sub(uint32_t base, uint32_t mode)
{
    uint32_t *w = (uint32_t *)phy_param;
    uint32_t *end = (uint32_t *)(phy_param + 0x2e4);
    uint32_t p = base + 12;
    uint8_t save = (uint8_t)mode;

    do {
        if (save) {
            uint8_t *dst = (uint8_t *)p;
            uint32_t shift;
            int i;
            for (i = 0, shift = 0; i < 4; i++, shift += 8)
                dst[i] = (uint8_t)(*w >> shift);
        } else {
            *w = SLOT(0x98, load_word_fn)(p);
        }
        w++;
        p += 4;
    } while (w != end);
}
