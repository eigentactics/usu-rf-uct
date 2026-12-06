/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];

void phy_init_param_set(uint32_t param)
{
    phy_param[679] = param & 1;
}
