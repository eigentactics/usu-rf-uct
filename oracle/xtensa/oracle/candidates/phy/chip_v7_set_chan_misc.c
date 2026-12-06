/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_rfpll.o .text.chip_v7_set_chan_misc. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void wr_rx_gain_mem(uint32_t a, uint32_t b, uint8_t *gain, uint8_t *t0, uint8_t *t1, uint8_t *t2,
                           uint32_t count, uint32_t zero);

void chip_v7_set_chan_misc(uint32_t channel)
{
    uint8_t gain = phy_param[241];
    uint8_t ch;

    wr_rx_gain_mem(0, 1, &gain, phy_param + 0x26c, phy_param + 0x290, phy_param + 0x210,
                   (uint8_t)(phy_param[0x1f6] + 1), 0);
    ch = (uint8_t)channel;
    SLOT(0x24c, void (*)(uint32_t))(1);
    SLOT(0x264, void (*)(uint32_t, uint32_t))(ch, 0);
}
