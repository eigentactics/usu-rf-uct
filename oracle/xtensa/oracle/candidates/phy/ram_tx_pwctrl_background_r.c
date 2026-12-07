/* Written by a Claude subagent (s3-lane writer batch C, compared result) from the ESP32-S3 retail disassembly of
 * libphy.a phy_track.o .text.ram_tx_pwctrl_background. */
#include <stdint.h>

/* result: compared: a2 is written for the return (last write at +0x6 reaches a return unread), although every pinned caller discards a10 (1 call(s)) */
/* argument 0: every pinned caller extends a2 (1 call(s): extui 8 x1); address never taken */
/* argument 1: every pinned caller extends a3 (1 call(s): extui 8 x1); address never taken */
/* external function, prototype not recovered: rfpll_cap_track */
/* external storage, type not recovered: g_phyFuns */
/* external storage, type not recovered: phy_param */
extern uint32_t rfpll_cap_track(uint32_t);
extern uint8_t *g_phyFuns;
extern uint32_t phy_param[];

typedef uint32_t (*fn0_t)(void);
typedef uint32_t (*fn1_t)(uint32_t);
typedef uint32_t (*fn2_t)(uint32_t, uint32_t);

#define PHYFUN(off) (*(void **)(g_phyFuns + (off)))

uint32_t ram_tx_pwctrl_background(uint32_t a0, uint32_t a1)
{
    uint8_t chan = (uint8_t)a0;
    uint8_t mode = (uint8_t)a1;
    uint32_t saved;

    saved = ((fn0_t)PHYFUN(0x160))();

    if ((phy_param[0x2a0 / 4] & 0xffff0000u) == 0) {
        ((fn0_t)PHYFUN(0x258))();
        ((fn2_t)PHYFUN(0x28c))(chan, mode);
        if (((uint8_t *)phy_param)[156] != 0)
            rfpll_cap_track(((uint8_t *)phy_param)[155]);
    }

    ((fn1_t)PHYFUN(0x164))(saved);
    return chan;
}
