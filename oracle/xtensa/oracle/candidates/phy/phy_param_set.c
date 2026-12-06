/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];

uint32_t phy_param_set(uint32_t value)
{
    uint32_t flag = (uint8_t)value != 0;

    phy_param[677] = (uint8_t)flag;
    return flag;
}
