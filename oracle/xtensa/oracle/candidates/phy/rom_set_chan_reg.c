/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
#define PB phy_param
typedef uint16_t __attribute__((may_alias)) half_t;
typedef int16_t __attribute__((may_alias)) shalf_t;
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

/* the second callee takes its seventh argument on the stack.  The retail body reads phy_param[498] once before the
 * first call and keeps it for the third call, but loads it again for the second and the last */
uint32_t rom_set_chan_reg(uint32_t a0)
{
    uint8_t mode = PB[498];

    SLOT(0x6c, void (*)(int32_t))((int8_t)PB[500]);
    SLOT(0x54, void (*)(int32_t, int32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))((int8_t)PB[498], (int8_t)PB[500], 0, PB[243], *(half_t *)(PB + 284), *(half_t *)(PB + 280), PB[282]);
    SLOT(0xc4, void (*)(uint32_t, uint8_t *, uint8_t *, uint32_t))(mode, PB + 0xb6, PB + 0xb9, PB[188]);
    SLOT(0x80, void (*)(int32_t))(*(shalf_t *)(PB + 356));
    if ((uint8_t)a0 == 0)
        return 0;
    SLOT(0x100, void (*)(uint8_t *, uint32_t))(PB + 0x158, PB[498]);
    return (uint8_t)a0;
}
