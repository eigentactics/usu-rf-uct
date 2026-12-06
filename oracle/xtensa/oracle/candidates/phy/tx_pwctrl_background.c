/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void ram_tx_pwctrl_background(uint32_t first, uint32_t second);

uint32_t tx_pwctrl_background(uint32_t first, uint32_t second)
{
    ram_tx_pwctrl_background((uint8_t)first, (uint8_t)second);
    return first;
}
