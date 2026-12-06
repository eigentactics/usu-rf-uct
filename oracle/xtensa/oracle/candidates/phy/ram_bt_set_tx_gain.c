/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
#define PB phy_param
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

/* the first callee takes eleven argument words: five of them on the stack.  The retail body returns with a2 still
 * holding the address of the second table */
uint32_t ram_bt_set_tx_gain(uint32_t gain)
{
    uint8_t level = (uint8_t)gain;

    SLOT(0x218, void (*)(uint8_t *, int32_t, int32_t, uint8_t *, uint8_t *, uint8_t *, uint8_t *, uint8_t *, int32_t, uint32_t, uint32_t))(PB + 0x179, (int8_t)PB[380], (int8_t)(PB[508] - PB[154]), PB + 0x68, PB + 0x20, PB + 0x76,
                                PB + 0x1aa, PB + 0x19a, -96, 3, level);
    SLOT(0x210, void (*)(uint32_t, uint32_t, uint8_t *, uint8_t *, uint8_t *, uint8_t *))(1, 16, PB + 0x19a, PB + 0x17e, PB + 0x182, PB + 0x180);
    SLOT(0x214, void (*)(uint8_t *))(PB + 0x1aa);
    return (uint32_t)(PB + 0x1aa);
}
