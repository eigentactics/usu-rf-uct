/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_rfpll.o .text.chip_v7_set_chan_offset. */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint32_t phy_freq_correct(uint32_t mode, int32_t offset);
extern uint32_t set_channel_rfpll_freq(int32_t channel, uint32_t mode, int32_t offset);

typedef uint32_t (*word_fn)(uintptr_t);
#define OFFSET16 (*(int16_t *)(phy_param + 224))

/* The retail body calls slots 0x160, 8 and 0xc with whatever a10 holds: the slot's own address for
 * 0x160, and the previous call's result for 8 and 0xc.  Slot 0x164 gets slot 0x160's result. */
void chip_v7_set_chan_offset(uint32_t input)
{
    int32_t offset = (int16_t)input;
    word_fn enter = SLOT(0x160, word_fn);
    uint32_t saved = enter((uintptr_t)enter);
    uint32_t r;

    OFFSET16 = (int16_t)((offset + 2) & -4);
    if (phy_param[286] != 0)
        OFFSET16 = (int16_t)((int8_t)phy_param[287] * 8 + (int16_t)((offset + 2) & -4));
    r = phy_freq_correct(1, OFFSET16);
    SLOT(0x8, word_fn)(r);
    r = set_channel_rfpll_freq((int8_t)phy_param[498], phy_param[243], OFFSET16);
    SLOT(0xc, word_fn)(r);
    SLOT(0x164, word_fn)(saved);
}
