/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

/* the retail body returns with a2 still holding the address of the last function it called through the table */
uint32_t target_power_backoff(uint32_t value)
{
    void (*last)(uint32_t);

    phy_param[154] = (uint8_t)value;
    SLOT(0x264, void (*)(uint32_t, uint32_t))(phy_param[498], 0);
    last = SLOT(0x270, void (*)(uint32_t));
    last(0);
    return (uint32_t)last;
}
