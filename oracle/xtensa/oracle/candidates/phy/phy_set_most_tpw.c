/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

void phy_set_most_tpw(uint32_t tpw)
{
    phy_param[152] = (uint8_t)tpw;
    SLOT(0x264, void (*)(uint32_t, uint32_t))(phy_param[498], 0);
}
