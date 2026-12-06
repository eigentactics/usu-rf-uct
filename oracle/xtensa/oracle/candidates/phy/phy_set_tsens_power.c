/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

void phy_set_tsens_power(uint32_t power)
{
    REG(0x60008850) = (REG(0x60008850) & 0xff3fffff) | ((uint8_t)power != 0 ? 0x00c00000 : 0);
}
