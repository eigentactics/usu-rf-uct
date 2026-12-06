/* Written by a Claude subagent (s3-lane writer batch C, compared result) from the ESP32-S3 retail disassembly of
 * libphy.a phy_init.o .text.phy_rfcal_data_sub. */
#include <stdint.h>

/* result: compared: a2 is written for the return (last write at +0x3d reaches a return unread), although every pinned caller discards a10 (1 call(s)) */
/* external storage, type not recovered: g_phyFuns */
/* external storage, type not recovered: phy_param */
extern uint8_t *g_phyFuns;
extern uint8_t phy_param[];

typedef uint32_t (*fn1_t)(uint32_t);

uint32_t phy_rfcal_data_sub(uint32_t base, uint32_t mode)
{
    uint32_t *w = (uint32_t *)phy_param;
    uint32_t *end = (uint32_t *)(phy_param + 0x2e4);
    uint8_t *p = (uint8_t *)base + 12;
    uint8_t m = (uint8_t)mode;

    do {
        if (m != 0) {
            int k;
            for (k = 0; k < 4; k++)
                p[k] = (uint8_t)(*w >> (8 * k));
        } else {
            *w = (*(fn1_t *)(g_phyFuns + 152))((uint32_t)p);
        }
        w++;
        p += 4;
    } while (w != end);

    return (uint32_t)p;
}
