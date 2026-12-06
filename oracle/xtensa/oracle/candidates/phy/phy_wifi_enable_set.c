/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

void phy_wifi_enable_set(uint32_t enable)
{
    uint32_t value = REG(0x6002600c);

    REG(0x6002600c) = (uint8_t)enable != 0 ? (value | 2) : (value & ~2u);
}
