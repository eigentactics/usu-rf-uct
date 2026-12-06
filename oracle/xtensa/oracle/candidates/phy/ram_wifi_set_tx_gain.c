/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
#define PB phy_param
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint8_t chip7_phy_init_ctrl[];
extern void ram_get_chan_target_power(uint32_t channel, int32_t a, uint8_t *out, uint8_t *b, uint32_t c, uint8_t *d, uint8_t *e);

/* the first callee takes one argument word on the stack, the second seven.  The retail body computes the difference
 * of two parameter bytes before the first call and keeps it.  It returns the busy byte when that is set, else with a2
 * still holding the address of the last function it called through the table */
uint32_t ram_wifi_set_tx_gain(uint32_t channel, uint32_t flags)
{
    uint8_t ch = (uint8_t)channel;
    uint32_t fl = (uint8_t)flags;
    uint8_t buf[16];
    int8_t diff;
    void (*last)(uint8_t *);

    if (PB[153] != 0)
        return PB[153];
    diff = (int8_t)(PB[507] - PB[154]);
    ram_get_chan_target_power(ch, (int8_t)PB[152], buf, PB + 0xf4, PB[260], chip7_phy_init_ctrl, PB + 0x105);
    if (PB[712] == 1)
        SLOT(0x228, void (*)(uint32_t, uint8_t *, uint8_t *, int32_t, int32_t, uint8_t *, uint8_t *, uint8_t *, uint8_t *, uint8_t *, uint8_t *, uint8_t *, uint32_t))(ch, PB + 0x2ca, buf, (int8_t)PB[713], diff, PB + 0xe,
                             PB + 0x20, PB + 0x44, PB + 0x1ba, PB + 0x1c8, PB + 0x1e4, PB, fl);
    else
        SLOT(0x228, void (*)(uint32_t, uint8_t *, uint8_t *, int32_t, int32_t, uint8_t *, uint8_t *, uint8_t *, uint8_t *, uint8_t *, uint8_t *, uint8_t *, uint32_t))(ch, PB + 0x16f, buf, (int8_t)PB[373], diff, PB + 0xe,
                             PB + 0x20, PB + 0x44, PB + 0x1ba, PB + 0x1c8, PB + 0x1e4, PB, fl);
    SLOT(0x210, void (*)(uint32_t, uint32_t, uint8_t *, uint8_t *, uint8_t *, uint8_t *))(0, 14, PB + 0x1e4, PB + 0x1c8, PB + 0x124, PB + 0x14c);
    last = SLOT(0x224, void (*)(uint8_t *));
    last(PB + 0x1ba);
    return (uint32_t)last;
}
