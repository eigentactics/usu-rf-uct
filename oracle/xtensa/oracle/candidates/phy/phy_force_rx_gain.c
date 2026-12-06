/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void rom_rx_gain_force(uint32_t enable, uint32_t gain);

uint32_t phy_force_rx_gain(uint32_t enable, uint32_t gain)
{
    rom_rx_gain_force((uint8_t)enable, (uint8_t)gain);
    return enable;
}
