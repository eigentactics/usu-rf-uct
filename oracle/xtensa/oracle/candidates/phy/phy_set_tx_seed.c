/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t phy_set_tx_seed(uint32_t seed)
{
    uint32_t value = (REG(0x6001c400) & 0xffffff80) | (seed & 0x7f);

    REG(0x6001c400) = value;
    return value;
}
