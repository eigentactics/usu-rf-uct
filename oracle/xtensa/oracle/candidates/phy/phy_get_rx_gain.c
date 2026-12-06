/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef uint32_t (*gain_fn)(int32_t, uint32_t, int32_t);

uint32_t phy_get_rx_gain(uint32_t level)
{
    int32_t first = (int8_t)SLOT(0x28, gain_fn)((int8_t)level, 0, -100);

    return (uint8_t)SLOT(0x28, gain_fn)(first + 95, phy_param[502], 0);
}
