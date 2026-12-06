/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];

void phy_track_temp_debug(uint32_t debug_flag, uint32_t track_temp)
{
    phy_param[738] = (uint8_t)debug_flag;
    phy_param[739] = (uint8_t)track_temp;
}
