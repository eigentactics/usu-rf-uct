/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern void phy_set_tsens_power(uint32_t on);

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t tsens_read_init_new(uint32_t a)
{
    REG(0x60008034) |= 0x00400000;
    REG(0x60008904) |= 0x80000000;
    REG(0x60008904) |= 0x20000000;
    phy_set_tsens_power(1);
    REG(0x60008850) &= 0xfeffffff;
    return a;
}
