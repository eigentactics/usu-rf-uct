/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_rfpll.o .text.chip_v7_set_chan. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
typedef int16_t __attribute__((may_alias)) shalf_t;
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void force_txrx_off(uint32_t on);
extern void set_channel_rfpll_freq(int32_t channel, uint32_t mode, int32_t offset);
extern void chip_v7_set_chan_misc(int32_t channel);
extern void chan14_mic_cfg(uint32_t enable);
extern void phy_11p_set(uint32_t mode, uint32_t arg);

void chip_v7_set_chan(uint32_t channel, uint32_t bandwidth)
{
    uint8_t ch = (uint8_t)channel;
    int32_t sch = (int8_t)ch;
    uint8_t bw = (uint8_t)bandwidth;
    uint32_t saved;
    int32_t offset;

    saved = SLOT(0x160, uint32_t (*)(void))();
    offset = *(shalf_t *)(phy_param + 224);
    if ((int8_t)phy_param[0x1f2] != sch)
        REG(0x6001c130) = REG(0x6001c130) | 0x1000;
    phy_param[0x1f4] = bw;
    phy_param[0x1f2] = ch;
    phy_param[0x1f3] = bw != 0;
    phy_param[0x2a8] = 1;

    SLOT(0x8, void (*)(void))();
    force_txrx_off(1);
    set_channel_rfpll_freq(sch, phy_param[243], offset);
    SLOT(0x6c, void (*)(int32_t))((int8_t)bw);
    chip_v7_set_chan_misc(sch);
    if (phy_param[230] != 0)
        chan14_mic_cfg(sch == 14);
    if (phy_param[239] != 0)
        phy_11p_set(phy_param[239], phy_param[240]);
    force_txrx_off(0);
    SLOT(0xc, void (*)(void))();
    SLOT(0x164, void (*)(uint32_t))(saved);
}
