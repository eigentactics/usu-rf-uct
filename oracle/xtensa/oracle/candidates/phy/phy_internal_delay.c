/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];

uint32_t phy_internal_delay(void)
{
    return phy_param[500] != 0 ? phy_param[238] : phy_param[237];
}
